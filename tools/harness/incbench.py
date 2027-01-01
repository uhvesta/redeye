#!/usr/bin/env -S python3 -I
"""incbench.py ROUNDS TARGETS EXE...: benchmark persistent worker incremental rebuilds.

Compares Bazel targets (from $REDEYE_AQ_JSON if present) or corpus repositories
(from $REDEYE_WORK/corpus/out/<name>), running each EXE in turn:
cold, worker first, warm unchanged, one body edit, one signature edit.
Prints medians in ms and CPU seconds of the worker alongside RSS in MB.

Environment variables:
  REDEYE_WORK     Work directory (default: ~/redeye-work)
  JAVA_HOME       JDK to use (default: auto-detect JDK 24, then any JDK)
  REDEYE_CP       Classpath file override (default: $REDEYE_WORK/corpus/cp)
  REDEYE_AQ_JSON  Optional Bazel aquery JSON file (default: $REDEYE_WORK/bz/aq.json)
  REDEYE_ROOT     Working directory for worker/cold compiles (default: $REDEYE_WORK)
"""
from __future__ import annotations

import glob
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
WORK = pathlib.Path(os.environ.get("REDEYE_WORK", os.path.expanduser("~/redeye-work")))
ROOT = pathlib.Path(os.environ.get("REDEYE_ROOT", str(WORK)))
AQ_JSON = pathlib.Path(os.environ.get("REDEYE_AQ_JSON", str(WORK / "bz" / "aq.json")))
CP_FILE = pathlib.Path(os.environ.get("REDEYE_CP", str(WORK / "corpus" / "cp")))


def parse_java_version(release_text: str) -> tuple[str | None, int | None]:
    """Parse JAVA_VERSION from a JDK release file into (raw_version, major)."""
    m = re.search(r'^JAVA_VERSION="([^"]+)"', release_text, re.M)
    if not m:
        return None, None
    raw = m.group(1)
    parts = re.findall(r"\d+", raw)
    if not parts:
        return raw, None
    major = int(parts[1]) if parts[0] == "1" and len(parts) > 1 else int(parts[0])
    return raw, major


def jdk_release_info(jdk: pathlib.Path) -> tuple[str | None, int | None]:
    """Read (raw_version, major) from jdk/release, or (None, None) if unavailable."""
    rel = jdk / "release"
    if not rel.is_file():
        return None, None
    try:
        text = rel.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None, None
    return parse_java_version(text)


def resolve_java_home(
    env_java_home: str | None = None,
    search_pats: list[str] | None = None,
    which_javac: str | None = None,
    use_env: bool = True,
) -> tuple[pathlib.Path, str]:
    """Locate a JDK home directory and return (path, selection_source)."""
    env = (
        env_java_home
        if env_java_home is not None
        else (os.environ.get("JAVA_HOME") if use_env else None)
    )
    stale_env: str | None = None
    if env:
        env_path = pathlib.Path(env)
        if (env_path / "bin" / "javac").exists():
            return env_path, "JAVA_HOME"
        stale_env = env

    def _tag(src: str) -> str:
        return f"{src}; JAVA_HOME={stale_env!r} missing bin/javac" if stale_env else src

    pats = (
        search_pats
        if search_pats is not None
        else [
            "~/.local-jdks/*/Contents/Home",
            "~/.local-jdks/*/*/Contents/Home",
            "~/.local-jdks/*/*",
            "~/.local-jdks/*",
            "/Library/Java/JavaVirtualMachines/*/Contents/Home",
            "/usr/lib/jvm/*",
        ]
    )
    found: list[tuple[int, pathlib.Path]] = []
    for pat in pats:
        for h in sorted(glob.glob(os.path.expanduser(pat))):
            p = pathlib.Path(h)
            if not (p / "bin" / "javac").exists():
                continue
            _, ver = jdk_release_info(p)
            if ver is None:
                continue
            if ver == 24:
                return p, _tag("auto-jdk24")
            found.append((ver, p))
    if found:
        found.sort(key=lambda x: x[0], reverse=True)
        return found[0][1], _tag("auto-highest")
    javac = which_javac if which_javac is not None else shutil.which("javac")
    if javac:
        return pathlib.Path(javac).resolve().parent.parent, _tag("PATH")
    hint = f" (JAVA_HOME={stale_env!r} missing bin/javac)" if stale_env else ""
    sys.exit(f"incbench.py: could not locate JDK{hint} (set JAVA_HOME)")


def detect_java_home() -> pathlib.Path:
    return resolve_java_home()[0]


def format_jdk_banner(
    java_home: pathlib.Path,
    source: str,
    *,
    tool: str = "incbench.py",
    work: pathlib.Path | None = None,
    cp_file: pathlib.Path | None = None,
    fuzz_javac: str | None = None,
    env_cp_explicit: bool = False,
) -> str:
    """Format a startup diagnostic line describing the selected JDK and paths."""
    javac_path = java_home / "bin" / "javac"
    raw_ver, major = jdk_release_info(java_home)
    ver_label = raw_ver or "unknown"
    parts = [f"{tool}: javac={javac_path} (version={ver_label}, source={source})"]
    if work is not None:
        parts.append(f"REDEYE_WORK={work}")
    if fuzz_javac is not None:
        parts.append(f"FUZZ_JAVAC={fuzz_javac}")
    lines = [" ".join(parts)]
    if "missing bin/javac" in source:
        lines.append(f"{tool}: warning: ignored invalid JAVA_HOME ({source})")
    if major is not None and major != 24:
        lines.append(
            f"{tool}: warning: selected JDK major {major} (preferred 24; set JAVA_HOME to override)"
        )
    if work is not None and not work.exists():
        lines.append(f"{tool}: warning: REDEYE_WORK directory does not exist: {work}")
    if env_cp_explicit and cp_file is not None and not cp_file.is_file():
        lines.append(f"{tool}: warning: REDEYE_CP file does not exist: {cp_file}")
    return "\n".join(lines)


def quote_argfile_arg(arg: str) -> str:
    """Quote a single argument for a javac/redeye @argfile."""
    if not arg:
        return '""'
    if arg.startswith("@") or any(
        ch.isspace() or ch in ('"', "'", "\\", "#") for ch in arg
    ):
        escaped = (
            arg.replace("\\", "\\\\")
            .replace('"', '\\"')
            .replace("\n", "\\n")
            .replace("\r", "\\r")
            .replace("\t", "\\t")
            .replace("\f", "\\f")
        )
        return f'"{escaped}"'
    return arg


def write_argfile(path: str | pathlib.Path, args: list[str]) -> pathlib.Path:
    """Write CLI arguments to a javac/redeye @argfile with safe quoting."""
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    body = "\n".join(quote_argfile_arg(a) for a in args) + ("\n" if args else "")
    p.write_text(body, encoding="utf-8")
    return p


def read_stderr_tail(
    path: str | pathlib.Path, max_lines: int = 40, max_bytes: int = 8192
) -> str:
    """Return the trailing lines of a worker stderr log, or empty string if unavailable."""
    if max_lines <= 0 or max_bytes <= 0:
        return ""
    p = pathlib.Path(path)
    try:
        size = p.stat().st_size
        if size == 0:
            return ""
        truncated = size > max_bytes
        with open(p, "rb") as fh:
            if truncated:
                fh.seek(size - max_bytes)
            raw = fh.read()
    except OSError:
        return ""
    text = raw.decode("utf-8", errors="replace")
    if truncated and "\n" in text:
        text = text.split("\n", 1)[1]
    lines = text.splitlines()
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        return ""
    return "\n".join(lines[-max_lines:])


def resolve_target_paths(
    name: str,
    work: pathlib.Path,
    aq_json: pathlib.Path,
    cp_file: pathlib.Path,
) -> tuple[pathlib.Path, pathlib.Path]:
    """Return (files_path, ref_json_path) for a corpus target or raise with path hints."""
    o = work / "corpus" / "out" / name
    files_path = o / "files"
    ref_path = o / "ref.json"
    if not files_path.is_file() or not ref_path.is_file():
        missing = [str(p) for p in (files_path, ref_path) if not p.is_file()]
        raise FileNotFoundError(
            f"target {name!r} not found (missing {', '.join(missing)}; "
            f"REDEYE_WORK={work}, REDEYE_AQ_JSON={aq_json}, REDEYE_CP={cp_file})"
        )
    return files_path, ref_path


def _load_worker_mod():
    worker_py = HERE.parent / "test_bazel_worker.py"
    sp = importlib.util.spec_from_file_location("test_bazel_worker", str(worker_py))
    if sp is None or sp.loader is None:
        raise RuntimeError(f"Cannot load {worker_py}")
    mod = importlib.util.module_from_spec(sp)
    sys.modules["test_bazel_worker"] = mod
    sp.loader.exec_module(mod)
    return mod


w = _load_worker_mod()
J24_PATH, J24_SOURCE = resolve_java_home()
J24 = str(J24_PATH)
ENV = dict(os.environ, JAVA_HOME=J24)
W = os.path.join(tempfile.gettempdir(), f"redeye-incwork-{os.getpid()}")
_digest_cache: dict[str, bytes] = {}


def digest(p: str, cache: bool) -> bytes:
    q = os.path.join(str(ROOT), p)
    if cache and q in _digest_cache:
        return _digest_cache[q]
    r = hashlib.sha256(open(q, "rb").read()).digest() if os.path.isfile(q) else b""
    if cache:
        _digest_cache[q] = r
    return r


class Target:
    def __init__(self, name: str, src: list[str], cp: list[str], rel: int, base: str) -> None:
        self.name = name
        self.cp = cp
        self.rel = rel
        self.src: list[str] = []
        self.dir = os.path.join(base, "src", name)
        for p in src:
            q = os.path.realpath(os.path.join(str(ROOT), p))
            d = self.dir + q
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copyfile(q, d)
            self.src.append(d)
        self.dig = {p: digest(p, False) for p in self.src}

    def write(self, p: str, text: str) -> None:
        with open(p, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        self.dig[p] = hashlib.sha256(text.encode()).digest()

    def args(self, out: str) -> list[str]:
        res = ["--release", str(self.rel), "-proc:none", "-nowarn"]
        if self.cp:
            res.extend(["-cp", ":".join(self.cp)])
        res.extend(["--output", out, "--verbose", "--target_label=//x:" + self.name, *self.src])
        return res

    def inputs(self):
        return [w.WorkerInput(p, self.dig[p]) for p in self.src] + [
            w.WorkerInput(p, digest(p, True)) for p in self.cp
        ]


def bazel_target(name: str, base: str) -> Target:
    if AQ_JSON.is_file():
        data = json.loads(AQ_JSON.read_text(encoding="utf-8"))
        for a in data.get("actions", []):
            args = a.get("arguments", [])
            v = (
                [x for f in a.get("paramFiles", []) for x in f.get("arguments", [])]
                if "--sources" not in args
                else args
            )

            def grab(k: str) -> list[str]:
                if k not in v:
                    return []
                i = v.index(k) + 1
                out: list[str] = []
                while i < len(v) and not v[i].startswith("--"):
                    out.append(v[i])
                    i += 1
                return out

            label = grab("--target_label")
            if label and label[0].rsplit(":")[-1] == name:
                return Target(
                    name,
                    [x for x in grab("--sources") if x.endswith(".java")],
                    grab("--classpath"),
                    21,
                    base,
                )

    files_path, ref_path = resolve_target_paths(name, WORK, AQ_JSON, CP_FILE)
    files = [
        ln.strip()
        for ln in files_path.read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    rel = int(json.loads(ref_path.read_text(encoding="utf-8"))["rel"])
    cp: list[str] = []
    if CP_FILE.is_file():
        cp = [x for x in CP_FILE.read_text(encoding="utf-8").strip().split(":") if x]
    return Target(name, files, cp, rel, base)


class Worker:
    def __init__(self, exe: str) -> None:
        os.makedirs(W, exist_ok=True)
        self.stderr_path = os.path.join(W, f"worker-{os.getpid()}-stderr.txt")
        self._stderr_fh = open(self.stderr_path, "a", encoding="utf-8")
        self.p = subprocess.Popen(
            [exe, "--persistent_worker"],
            cwd=str(ROOT),
            env=ENV,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=self._stderr_fh,
        )

    def stderr_tail(self, max_lines: int = 40, max_bytes: int = 8192) -> str:
        try:
            self._stderr_fh.flush()
        except (OSError, ValueError):
            pass
        return read_stderr_tail(self.stderr_path, max_lines=max_lines, max_bytes=max_bytes)

    def cpu(self) -> float:
        stat_path = f"/proc/{self.p.pid}/stat"
        if os.path.isfile(stat_path):
            raw = open(stat_path, encoding="utf-8").read()
            end = raw.rfind(")")
            if end != -1:
                fields = raw[end + 2 :].split()
                if len(fields) >= 13:
                    ticks = os.sysconf("SC_CLK_TCK")
                    return (int(fields[11]) + int(fields[12])) / float(ticks)
        out = subprocess.run(
            ["ps", "-o", "time=", "-p", str(self.p.pid)],
            capture_output=True,
            text=True,
            check=False,
        ).stdout.strip()
        if not out:
            return 0.0
        m, x = out.rsplit(":", 1)
        h = 0
        if ":" in m:
            h_s, m = m.split(":")
            h = int(h_s)
        return h * 3600 + int(m) * 60 + float(x)

    def rss(self) -> int:
        status_path = f"/proc/{self.p.pid}/status"
        if os.path.isfile(status_path):
            for line in open(status_path, encoding="utf-8"):
                if line.startswith("VmRSS:"):
                    parts = line.split()
                    if len(parts) >= 2 and parts[1].isdigit():
                        return int(parts[1]) // 1024
        out = subprocess.run(
            ["ps", "-o", "rss=", "-p", str(self.p.pid)],
            capture_output=True,
            text=True,
            check=False,
        ).stdout.strip()
        return int(out) // 1024 if out.isdigit() else 0

    def run(self, t: Target, out: str, digests: bool = True):
        req = w.WorkRequest(arguments=t.args(out), inputs=t.inputs() if digests else [])
        q = w.write_delimited(w.encode_work_request(req))
        c = self.cpu()
        a = time.time()
        assert self.p.stdin is not None and self.p.stdout is not None
        try:
            self.p.stdin.write(q)
            self.p.stdin.flush()
            frame = w.read_delimited_stream(self.p.stdout)
            if frame is None:
                raise EOFError("worker closed stdout before sending WorkResponse")
            resp = w.decode_work_response(frame)
        except (OSError, EOFError, ValueError, TypeError) as exc:
            tail = self.stderr_tail()
            rc = self.p.poll()
            msg = f"worker failed during run (exit={rc}): {exc}"
            if tail:
                msg += f"\n--- worker stderr tail ({self.stderr_path}) ---\n{tail}"
            raise RuntimeError(msg) from exc
        return time.time() - a, self.cpu() - c, resp

    def close(self) -> None:
        if self.p.stdin is not None and not self.p.stdin.closed:
            try:
                self.p.stdin.close()
            except OSError:
                pass
        self.p.wait()
        try:
            self._stderr_fh.close()
        except OSError:
            pass


def classes(jar_path: str) -> dict[str, bytes]:
    with zipfile.ZipFile(jar_path) as zf:
        return {n: zf.read(n) for n in zf.namelist() if n.endswith(".class")}


def cold(exe: str, t: Target, out: str):
    argfile = f"{out}.args"
    write_argfile(argfile, t.args(out))
    a = time.time()
    u = os.times()
    r = subprocess.run([exe, "@" + argfile], cwd=str(ROOT), env=ENV, capture_output=True, text=True)
    v = os.times()
    return time.time() - a, (v[2] + v[3] - u[2] - u[3]), r


# The first method with a body in a plain class: where to put a statement, and where a method.
METHOD_RE = re.compile(
    r"\n( {2,4})(?:public|private|protected|static|final| )+[\w<>\[\]., ?]+ \w+\([^()]*\)[^;{}=]*\{\n"
)


def spot(t: Target):
    hits = []
    for p in t.src:
        text = open(p, encoding="utf-8").read()
        m = METHOD_RE.search(text)
        if m and re.search(r"\n(public )?(final |abstract )*class ", text):
            hits.append((p, text, m))
    return hits[len(hits) // 2]


def _fmt_exe(path: str) -> str:
    try:
        return os.path.relpath(path, str(WORK))
    except ValueError:
        return os.path.basename(path)


def main() -> None:
    if len(sys.argv) < 4:
        sys.exit(f"usage: {sys.argv[0]} ROUNDS TARGET1[,TARGET2...] EXE...")
    rounds = int(sys.argv[1])
    names = sys.argv[2].split(",")
    exes = [os.path.realpath(e) for e in sys.argv[3:]]
    print(
        format_jdk_banner(
            J24_PATH,
            J24_SOURCE,
            tool="incbench.py",
            work=WORK,
            cp_file=CP_FILE,
            env_cp_explicit=bool(os.environ.get("REDEYE_CP")),
        ),
        file=sys.stderr,
        flush=True,
    )
    os.makedirs(W, exist_ok=True)
    try:
        for name in names:
            t = bazel_target(name, W)
            p, x, m = spot(t)
            results: dict[tuple[str, str], list[tuple[float, float]]] = {}
            notes: dict[tuple[str, str], str] = {}

            def add(kind: str, exe: str, res) -> None:
                results.setdefault((kind, exe), []).append(res[:2])
                raw = getattr(res[2], "output", None) or getattr(res[2], "stderr", "")
                notes[(kind, exe)] = raw.strip().split("\n")[0][:110]

            jar = os.path.join(W, f"{name}.jar")
            for _ in range(min(rounds, 3)):
                for exe in exes:
                    add("cold", exe, cold(exe, t, jar))
            workers = {exe: Worker(exe) for exe in exes}
            try:
                for exe in exes:
                    add("worker first", exe, workers[exe].run(t, jar))
                for r in range(rounds):
                    t.write(p, x)
                    for exe in exes:
                        workers[exe].run(t, jar)
                    for exe in exes:
                        add("unchanged", exe, workers[exe].run(t, jar))
                    t.write(
                        p,
                        x[: m.end()]
                        + f"{m[1] * 2}int zz{r} = {r}; if (zz{r} > 5) zz{r}++;\n"
                        + x[m.end() :],
                    )
                    for exe in exes:
                        add("body edit", exe, workers[exe].run(t, jar))
                    h = re.search(r"\n(public )?(final |abstract )*class [^{]*\{", x)
                    assert h is not None
                    t.write(
                        p,
                        x[: h.end()]
                        + f"\n{m[1]}static int zz{r}(int a) {{ return a + {r}; }}"
                        + x[h.end() :],
                    )
                    for exe in exes:
                        add("signature edit", exe, workers[exe].run(t, jar))
                print(f"{name}: {len(t.src)} files, {len(t.cp)} jars; edits in {os.path.basename(p)}")
                for (kind, exe), vals in results.items():
                    med_ms = statistics.median(a for a, _ in vals) * 1000
                    med_cpu = statistics.median(c for _, c in vals)
                    print(
                        f"  {kind:15} {_fmt_exe(exe):28} {med_ms:8.1f} ms {med_cpu:7.2f} s cpu  {notes[(kind, exe)]}",
                        flush=True,
                    )
                for exe in exes:
                    print("  memory", _fmt_exe(exe), workers[exe].rss(), "MB")
            finally:
                for worker in workers.values():
                    worker.close()
    finally:
        shutil.rmtree(W, ignore_errors=True)


if __name__ == "__main__":
    main()
