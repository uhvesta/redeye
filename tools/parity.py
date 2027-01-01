#!/usr/bin/env python3
"""Does redeye match javac, case by case, on every release it claims?

    tools/parity.py                          every case x release 8..25 x {cli, worker}
    tools/parity.py --only java16 --release 16,17,21 --mode cli
    tools/parity.py --only 'neg_*/Missing*' -v
    tools/parity.py --check-corpus           only javac: is each case what its directory says it is?

Exit code 0: every native result matches javac. 1: mismatches. 2: the harness or the corpus is broken.

What is compared for one (case, release, mode):
  accept/reject and the line of the first error; if both accept, ClassParity (verifier, HotSpot linking, members,
  flags, attributes); if the case has a main method, its stdout and outcome on a verifying JVM.

A compile that redeye hands to javac proves nothing about redeye, so it must never look like a pass. The harness gives
redeye a JAVA_HOME whose `java` is a stub: a request to the helper JVM comes back as an error with FALLBACK_MARK. Such
a result is counted as `fallback`, whatever the tier lines say. --real-fallback runs those cases again with the real JDK.

Results of a release that no installed JDK can compile for (25 with JDK 24) are UNVERIFIED: they are compared with
`javac <newest> --release <newest> --enable-preview`, listed apart, and never counted as a pass or a failure.

Cases: tools/parity_cases/<group>/<Name>.java, or a directory <Name>/ with several files. Group javaN or javaN_topic:
javac accepts from release N on. neg_*: javac rejects. neg_release: javac rejects at some release and accepts at 25.
"""
from __future__ import annotations

import argparse
import base64
import collections
import concurrent.futures as cf
import dataclasses
import fnmatch
import glob
import hashlib
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.dont_write_bytecode = True
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import test_bazel_worker as proto  # noqa: E402

RELEASES = range(8, 26)
FALLBACK_MARK = "PARITY-FALLBACK-TO-JAVAC"
SOFT = {"INNERREF", "SYNTH"}  # see ClassParity.java; a mismatch only with --strict
ERR_LINE = re.compile(r"^(.*?\.java):(\d+): error: (.*)$", re.M)
CACHE = Path(tempfile.gettempdir()) / "redeye-parity-cache"

# Worst first: a result gets the first verdict that applies.
# (ok-accept: both accept and everything compared is the same; ok-reject: both reject on the same line)
FAILS = ["crash", "false-accept", "false-reject", "bad-bytecode", "wrong-output", "wrong-line", "wrong-shape"]
MEANING = {
    "crash": "redeye died, hung or failed without a diagnostic",
    "false-accept": "javac rejects, redeye accepts",
    "false-reject": "javac accepts, redeye rejects",
    "bad-bytecode": "verifier error or HotSpot refuses to link",
    "wrong-output": "the program prints or ends differently",
    "wrong-line": "both reject, first error on another line",
    "wrong-shape": "members, flags or attributes differ",
}


def die(msg: str):
    print(f"parity: {msg}", file=sys.stderr)
    sys.exit(2)


# ---------------------------------------------------------------- JDKs

def find_jdks() -> dict[int, Path]:
    """feature version -> newest home. Reads the `release` file, starts nothing."""
    found: dict[int, tuple[tuple, Path]] = {}
    pats = ["/Library/Java/JavaVirtualMachines/*/Contents/Home", "~/Library/Java/JavaVirtualMachines/*/Contents/Home",
            "~/.local-jdks/*/*/Contents/Home", "~/.local-jdks/*/Contents/Home", "~/.local-jdks/*/*", "~/.local-jdks/*",
            "/usr/lib/jvm/*"]
    javac = shutil.which("javac")
    path_home = [str(Path(javac).resolve().parent.parent)] if javac else []
    for home in [os.environ.get("JAVA_HOME", "")] + path_home + [p for q in pats for p in sorted(glob.glob(os.path.expanduser(q)))]:
        if not home:
            continue
        hp = Path(home).resolve()
        rel = hp / "release"
        if not rel.is_file() or not (hp / "bin/javac").exists():
            continue
        m = re.search(r'^JAVA_VERSION="([^"]+)"', rel.read_text(), re.M)
        if not m:
            continue
        v = tuple(int(x) for x in re.findall(r"\d+", m[1]))
        feature = v[1] if v[0] == 1 else v[0]
        if feature not in found or found[feature][0] < v:
            found[feature] = (v, hp)
    return {k: found[k][1] for k in sorted(found)}


# ---------------------------------------------------------------- cases

@dataclasses.dataclass
class Case:
    group: str
    name: str
    files: list[Path]
    digest: str

    @property
    def id(self):
        return f"{self.group}/{self.name}"


def load_cases(root: Path, only: list[str]) -> list[Case]:
    cases = []
    for group in sorted(p for p in root.iterdir() if p.is_dir()):
        for e in sorted(group.iterdir()):
            if e.is_dir():
                files = sorted(e.rglob("*.java"))
            elif e.suffix == ".java":
                files = [e]
            else:
                continue
            cid = f"{group.name}/{e.stem}"
            if not files or only and not any(cid == o or group.name == o or fnmatch.fnmatch(cid, o) or o in cid for o in only):
                continue
            h = hashlib.sha256()
            for f in files:
                h.update(f"{f.relative_to(group)}\0".encode() + f.read_bytes() + b"\0")
            cases.append(Case(group.name, e.stem, files, h.hexdigest()))
    return cases


# ---------------------------------------------------------------- warm JVM (reference javac, ClassParity, runs)

class JavaServer:
    """One JVM, many requests in flight. If it dies, its requests are sent once more to a new one."""

    def __init__(self, home: Path, threads: int):
        src = [TOOLS / "ClassParity.java", TOOLS / "ParityServer.java"]
        rel = (home / "release").read_bytes()
        self.key = hashlib.sha256(b"".join(s.read_bytes() for s in src) + rel).hexdigest()[:16]
        # a reference depends on the JDK and on the server, not on ClassParity
        self.ref_key = hashlib.sha256(src[1].read_bytes() + rel).hexdigest()
        self.classes = CACHE / f"server-{self.key}"
        if not self.classes.exists():
            CACHE.mkdir(parents=True, exist_ok=True)
            tmp = tempfile.mkdtemp(dir=CACHE)
            subprocess.run([str(home / "bin/javac"), "-d", tmp, *map(str, src)], check=True)
            try:
                os.rename(tmp, self.classes)
            except OSError:
                shutil.rmtree(tmp, ignore_errors=True)
        self.cmd = [str(home / "bin/java"), "-Xverify:all", "-XX:+IgnoreUnrecognizedVMOptions", "-XX:-PrintWarnings",
                    "-Xshare:auto", "-Xmx3g", "-XX:+UseParallelGC", "-Dfile.encoding=UTF-8", "-Duser.language=en",
                    "-cp", str(self.classes), "ParityServer", str(threads)]
        self.lock = threading.Lock()
        self.pending: dict[int, tuple[cf.Future, str, int]] = {}
        self.next = 0
        self.closed = False
        self.start()

    def start(self):
        self.p = subprocess.Popen(self.cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        threading.Thread(target=self.read, args=(self.p,), daemon=True).start()

    def read(self, p):
        while True:
            head = p.stdout.readline()
            if not head:
                break
            i, n = head.split(b"\t")
            body = p.stdout.read(int(n)).decode("utf-8", "replace")
            with self.lock:
                fut = self.pending.pop(int(i))[0]
            fut.set_result(body)
        with self.lock:
            if self.closed:
                return
            again, self.pending = list(self.pending.values()), {}
            self.start()
            for fut, line, tries in again:
                if tries:
                    fut.set_result("INTERNAL the JVM died on this request twice")
                else:
                    self.put(fut, line, 1)

    def put(self, fut, line, tries):
        self.next += 1
        self.pending[self.next] = (fut, line, tries)
        try:
            self.p.stdin.write(f"{self.next}\t{line}\n".encode())
            self.p.stdin.flush()
        except OSError:
            pass  # the reader sees the end of the stream and sends it again

    def ask(self, *fields) -> str:
        fut = cf.Future()
        with self.lock:
            self.put(fut, "\t".join(map(str, fields)), 0)
        return fut.result(timeout=300)

    def close(self):
        with self.lock:
            self.closed = True
        self.p.kill()
        self.p.wait()


def parse_run(line: str) -> list[str]:
    _, outcome, b64 = line.split("\t")
    return [outcome, base64.b64decode(b64).decode("utf-8", "replace")]


class References:
    def __init__(self, server: JavaServer, newest: int):
        self.server, self.newest = server, newest
        self.dir = CACHE / "ref"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.computed = 0

    def get(self, case: Case, release: int) -> dict:
        proxy = release > self.newest
        key = hashlib.sha256(f"{self.server.ref_key} {case.digest} {release} {proxy}".encode()).hexdigest()[:32]
        meta, jar = self.dir / f"{key}.json", self.dir / f"{key}.jar"
        try:
            return json.loads(meta.read_text())
        except (OSError, ValueError):
            pass
        self.computed += 1
        tmpjar = self.dir / f"{key}.{os.getpid()}.tmp"
        text = self.server.ask("REF", self.newest if proxy else release, int(proxy), tmpjar, *case.files)
        lines = text.splitlines()
        if not lines or lines[0] not in ("ok", "fail"):
            raise RuntimeError(f"reference javac failed on {case.id} at {release}: {text[:2000]}")
        r = {"ok": lines[0] == "ok", "proxy": proxy, "jar": str(jar), "main": "", "run": None, "unstable": False, "errors": []}
        for l in lines[1:]:
            m = ERR_LINE.match(l)
            if m:
                r["errors"].append([os.path.basename(m[1]), int(m[2]), m[3]])
            elif l.startswith("error: ") or l.startswith("INTERNAL"):
                r["errors"].append(["", 0, l])
            elif l.startswith("MAIN "):
                r["main"] = l[5:]
            elif l.startswith("RUN\t"):
                r["run"] = parse_run(l)
            elif l == "UNSTABLE":
                r["unstable"] = True
        if r["ok"]:
            os.replace(tmpjar, jar)
        tmp = meta.with_suffix(f".{os.getpid()}.jtmp")
        tmp.write_text(json.dumps(r))
        os.replace(tmp, meta)
        return r


# ---------------------------------------------------------------- the stub helper JVM

class StubHelper:
    """A JAVA_HOME like the real one, except that redeye's helper JVM is this process and answers FALLBACK_MARK."""

    def __init__(self, real: Path, tmp: Path):
        self.sock = socket.create_server(("127.0.0.1", 0), backlog=128)
        port = self.sock.getsockname()[1]
        self.home = tmp / "stub-jdk"
        (self.home / "bin").mkdir(parents=True)
        for e in real.iterdir():
            if e.name != "bin":
                (self.home / e.name).symlink_to(e)
        for name, body in {
            # called as: java ... RedeyeHelper --serve PORT_FILE [PID] | --one-shot CWD ARG...
            "java": f'case " $* " in *" --serve "*) while [ $# -gt 0 ]; do if [ "$1" = "--serve" ]; then echo {port} > "$2"; break; fi; shift; done;; *) echo {FALLBACK_MARK} >&2; exit 97;; esac',
            # called as: javac -d DIR RedeyeHelper.java
            "javac": 'touch "$2/RedeyeHelper.class"',
        }.items():
            f = self.home / "bin" / name
            f.write_text(f"#!/bin/sh\n{body}\n")
            f.chmod(0o755)
        self.env = {**os.environ, "JAVA_HOME": str(self.home), "XDG_CACHE_HOME": str(tmp / "stub-cache")}
        self.env.pop("REDEYE_TRACE", None)
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self):
        while True:
            c, _ = self.sock.accept()
            threading.Thread(target=self.answer, args=(c,), daemon=True).start()

    @staticmethod
    def answer(c):
        # frame: magic u32, version u16, opcode u16, seq u32, length u32, payload, FNV-1a u32 (ap/shm.blood)
        with c:
            try:
                head = StubHelper.exactly(c, 16)
                magic, ver, op, seq, n = struct.unpack(">IHHII", head)
                StubHelper.exactly(c, n + 4)
                msg = FALLBACK_MARK.encode()
                body = struct.pack(">iI", 97, len(msg)) + msg
                frame = struct.pack(">IHHII", magic, ver, op, seq, len(body)) + body
                h = 0x811C9DC5
                for b in frame:
                    h = (h ^ b) * 0x01000193 & 0xFFFFFFFF
                c.sendall(frame + struct.pack(">I", h))
            except OSError:
                pass

    @staticmethod
    def exactly(c, n):
        b = b""
        while len(b) < n:
            d = c.recv(n - len(b))
            if not d:
                raise OSError("eof")
            b += d
        return b


# ---------------------------------------------------------------- redeye

@dataclasses.dataclass
class Outcome:
    exit: int | None  # None: died or hung
    text: str
    jar: Path


class Cli:
    def __init__(self, exe: Path, env: dict, tmp: Path, timeout: float):
        self.exe, self.env, self.tmp, self.timeout = exe, env, tmp, timeout

    def compile(self, files, release: int, tag: str) -> Outcome:
        cwd = self.tmp / f"cli-{tag}"
        cwd.mkdir()
        jar = cwd / "out.jar"
        try:
            p = subprocess.run([str(self.exe), "--verbose", "--release", str(release), "--output", str(jar), *map(str, files)],
                               cwd=cwd, env=self.env, capture_output=True, timeout=self.timeout, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired as e:
            return Outcome(None, f"no answer in {self.timeout:.0f}s\n" + (e.stderr or b"").decode("utf-8", "replace"), jar)
        text = (p.stdout + p.stderr).decode("utf-8", "replace")
        return Outcome(p.returncode if p.returncode >= 0 else None, text if p.returncode >= 0 else f"signal {-p.returncode}\n{text}", jar)

    def close(self):
        pass


class Javac:
    """--mode javac: the reference judged as if it were redeye. Anything but a clean pass is a bug in this harness."""

    def __init__(self, refs, cases):
        self.refs, self.by_files = refs, {tuple(c.files): c for c in cases}

    def compile(self, files, release: int, tag: str) -> Outcome:
        r = self.refs.get(self.by_files[tuple(files)], release)
        return Outcome(0 if r["ok"] else 1, "\n".join(f"{f}:{n}: error: {m}" if n else m for f, n, m in r["errors"]), Path(r["jar"]))

    def close(self):
        pass


class Worker:
    """One persistent worker for all requests; a new one only after a crash or a hang."""

    def __init__(self, exe: Path, env: dict, tmp: Path, timeout: float):
        self.exe, self.env, self.tmp, self.timeout = exe, env, tmp, timeout
        self.lock = threading.Lock()
        self.p = None
        self.id = self.restarts = 0

    def compile(self, files, release: int, tag: str) -> Outcome:
        d = self.tmp / f"worker-{tag}"
        d.mkdir()
        jar = d / "out.jar"
        args = ["--release", str(release), "--verbose", "--output", str(jar), f"--target_label=//parity:{tag}", *map(str, files)]
        (d / "args").write_text("\n".join(args) + "\n")
        with self.lock:
            if self.p is None:
                self.log = open(self.tmp / "worker.err", "w+b")
                self.p = subprocess.Popen([str(self.exe), "--persistent_worker"], cwd=self.tmp, env=self.env,
                                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log)
            self.id += 1
            hung = threading.Event()
            p = self.p
            timer = threading.Timer(self.timeout, lambda: (hung.set(), p.kill()))
            timer.start()
            why = ""
            r = None
            try:
                p.stdin.write(proto.write_delimited(proto.encode_work_request(proto.WorkRequest(arguments=[f"@{d / 'args'}"], request_id=self.id))))
                p.stdin.flush()
                raw = proto.read_delimited_stream(p.stdout)
                r = proto.decode_work_response(raw) if raw is not None else None
                if r is not None and r.request_id != self.id:
                    why, r = f"answered request {r.request_id} instead of {self.id}", None
            except (OSError, EOFError, ValueError) as e:
                why = str(e)
            timer.cancel()
            if r is None:
                p.kill()
                code = p.wait()
                self.log.seek(0)
                tail = self.log.read()[-1500:].decode("utf-8", "replace")
                self.p = None
                self.restarts += 1
                return Outcome(None, f"worker {'hung' if hung.is_set() else f'died, exit {code}'} {why}\n{tail}", jar)
        return Outcome(r.exit_code, r.output, jar)

    def close(self):
        if self.p:
            self.p.stdin.close()
            try:
                self.p.wait(5)
            except subprocess.TimeoutExpired:
                self.p.kill()


# ---------------------------------------------------------------- judging

def judge(case: Case, release: int, mode: str, o: Outcome, ref: dict, server: JavaServer, a) -> dict:
    r = {"case": case.id, "group": case.group, "release": release, "mode": mode, "tier": "native", "verdict": "pass",
         "also": [], "detail": [], "soft": [], "unverified": ref["proxy"], "javac_ok": ref["ok"], "exit": o.exit}
    if FALLBACK_MARK in o.text:
        why = re.search(r"fallback: (.*)|emit failed \((.*)\)", o.text)
        return {**r, "tier": "fallback", "verdict": "fallback", "detail": [next(g for g in why.groups() if g)] if why else []}
    if "tier=Normal" in o.text or "tier=Hotish" in o.text:
        raise RuntimeError(f"{case.id}@{release} {mode}: javac tier reported, but the stub was not called:\n{o.text}")
    bad: dict[str, list[str]] = {}
    mine = ERR_LINE.search(o.text)
    first = ref["errors"][0] if ref["errors"] else None
    if o.exit is None or o.exit not in (0, 1) or o.exit == 0 and not o.jar.exists():
        bad["crash"] = [f"exit {o.exit}: " + re.sub(r"^\[redeye\].*\n", "", o.text, flags=re.M).strip()[-600:].replace("\n", " | ")]
    elif ref["ok"] and o.exit:
        bad["false-reject"] = [f"{os.path.basename(mine[1])}:{mine[2]}: {mine[3]}" if mine else o.text.strip()[-600:]]
    elif not ref["ok"] and not o.exit:
        bad["false-accept"] = [f"javac: {first[0]}:{first[1]}: {first[2]}"]
    elif not ref["ok"]:
        r["same_message"] = bool(mine) and mine[3].strip() == first[2].strip()
        r["same_lines"] = [int(m[2]) for m in ERR_LINE.finditer(o.text)] == [e[1] for e in ref["errors"]]
        want = f"{first[0]}:{first[1]}: {first[2]}"
        if not mine:
            bad["wrong-line"] = [f"no `file:line: error:` in the output; javac: {want}"]
        elif (os.path.basename(mine[1]), int(mine[2])) != (first[0], first[1]) and first[1] > 0:
            bad["wrong-line"] = [f"redeye: {os.path.basename(mine[1])}:{mine[2]}: {mine[3]}; javac: {want}"]
        elif a.strict and not (r["same_message"] and r["same_lines"]):
            bad["wrong-line"] = [f"strict, messages differ: redeye: {mine[3]}; javac: {want}"]
    else:
        text = server.ask("CHECK", o.jar, ref["jar"], int(ref["proxy"]), int(a.code), ref["main"])
        if text.startswith("INTERNAL"):
            bad["bad-bytecode"] = [text[:600]]
        for l in text.splitlines():
            kind = l.split(" ", 1)[0]
            if l.startswith("RUN\t"):
                got = parse_run(l)
                if got != ref["run"]:
                    bad["wrong-output"] = [diff_run(got, ref["run"])]
            elif kind == "SUMMARY":
                m = re.search(r"code=(\d+)/(\d+) lines=(\d+)/(\d+)", l)
                r["code"], r["lines"] = [int(m[1]), int(m[2])], [int(m[3]), int(m[4])]
            elif kind in ("VERIFY", "LINK"):
                bad.setdefault("bad-bytecode", []).append(l)
            elif kind in SOFT:
                r["soft"].append(l)
                if a.strict:
                    bad.setdefault("wrong-shape", []).append(l)
            elif kind in ("MISSING", "EXTRA", "CLASS", "ATTR"):
                bad.setdefault("wrong-shape", []).append(l)
            elif a.code and not text.startswith("INTERNAL"):
                r.setdefault("codediff", []).append(l)
        if a.strict and r.get("code") and (r["code"][0] < r["code"][1] or r["lines"][0] < r["lines"][1]):
            bad.setdefault("wrong-shape", []).append(f"strict: code same {r['code']}, line numbers same {r['lines']}")
    for v in FAILS:
        if v in bad:
            if r["verdict"] == "pass":
                r["verdict"] = v
            else:
                r["also"].append(v)
            r["detail"] += bad[v]
    return r


def diff_run(got, want):
    if got[0] != want[0]:
        return f"redeye ends `{got[0][:300]}`, javac ends `{want[0][:200]}`"
    g, w = got[1].splitlines(), want[1].splitlines()
    for i in range(max(len(g), len(w))):
        x, y = g[i] if i < len(g) else "<nothing>", w[i] if i < len(w) else "<nothing>"
        if x != y:
            return f"output line {i + 1}: redeye `{x[:200]}`, javac `{y[:200]}`"
    return "output differs in line ends"


def real_fallback(case, release, o: Outcome, ref) -> str | None:
    """With the real JDK behind it, a fallback must give exactly javac's answer."""
    if o.exit is None:
        return f"died: {o.text[-300:]}"
    if (o.exit == 0) != ref["ok"]:
        return f"exit {o.exit}, javac {'accepts' if ref['ok'] else 'rejects'}: {o.text[-300:]}"
    if ref["ok"]:
        import zipfile
        def classes(p):
            with zipfile.ZipFile(p) as z:
                return {n: z.read(n) for n in z.namelist() if n.endswith(".class")}
        x, y = classes(o.jar), classes(ref["jar"])
        if x != y:
            return f"classes differ from javac's: {sorted(n for n in x.keys() | y.keys() if x.get(n) != y.get(n))}"
    return None


# ---------------------------------------------------------------- the corpus itself

def min_release(group: str) -> int | None:
    m = re.fullmatch(r"java(\d+)(_\w+)?", group)
    return int(m[1]) if m else None


def check_corpus(cases, refs: References, pool) -> list[str]:
    """A case is only worth something if javac says what its directory claims."""
    jobs = [(c, r) for c in cases for r in RELEASES]
    got = collections.defaultdict(dict)
    for (c, rel), r in zip(jobs, pool.map(lambda t: refs.get(*t), jobs)):
        got[c.id][rel] = r
    bad = []

    def complain(c, rels, what):
        if rels:
            bad.append(f"{c.id}@{spans(rels)}: {what}; {got[c.id][rels[-1]]['errors'][:1]}")
    for c in cases:
        g, n = got[c.id], min_release(c.group)
        real = [r for r in RELEASES if r <= refs.newest]
        if n is not None:
            complain(c, [r for r in RELEASES if r >= n and not g[r]["ok"]], "expected javac to accept")
        elif c.group == "neg_release":
            complain(c, [RELEASES[-1]] if not g[RELEASES[-1]]["ok"] else [], "expected javac to accept")
            complain(c, real if all(g[r]["ok"] for r in real) else [], "expected javac to reject at some release")
        elif c.group in ("extremes", "jdk_versions"):
            pass
        else:
            # not at every release: `_` was a name once
            complain(c, [r for r in real[-1:] if g[r]["ok"]], "expected javac to reject")
        complain(c, [r for r in real if g[r]["unstable"]], "two runs of javac's classes print different output")
        complain(c, [r for r in real if g[r]["run"] and g[r]["run"][0] != "0"], "the reference program fails")
        complain(c, [r for r in real if not g[r]["ok"] and (not g[r]["errors"] or g[r]["errors"][0][1] < 1)], "javac rejects without a line number")
    return bad


def cross_check(cases, refs: References, jdks, pool, out=None) -> list[str]:
    """Compares `javac <newest> --release N` with JDK N's own javac: accept/reject and line of the first error."""
    diffs = []
    jobs = [(c, n) for n in jdks if 8 <= n < refs.newest for c in cases]

    def one(job):
        c, n = job
        key = hashlib.sha256((c.digest + str(jdks[n]) + (jdks[n] / "release").read_text() + "utf8").encode()).hexdigest()[:32]
        f = refs.dir / f"{key}.own"
        if not f.exists():
            with tempfile.TemporaryDirectory(dir=CACHE) as d:
                p = subprocess.run(
                    [str(jdks[n] / "bin/javac"), "-J-Duser.language=en", "-J-XX:TieredStopAtLevel=1", "-encoding", "UTF-8", "-d", d, *map(str, c.files)],
                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                )
            m = ERR_LINE.search(p.stderr)
            f.write_text(f"{p.returncode} {os.path.basename(m[1]) if m else ''} {m[2] if m else 0}")
        own, r = f.read_text().split(" "), refs.get(c, n)
        if (own[0] == "0") != r["ok"]:
            return f"{c.id}@{n}: JDK {n} {'accepts' if own[0] == '0' else 'rejects'}, --release {n} {'accepts' if r['ok'] else 'rejects'} {r['errors'][:1]}"
        if not r["ok"] and [own[1], int(own[2])] != r["errors"][0][:2]:
            return f"{c.id}@{n}: first error: JDK {n} {own[1]}:{own[2]}, --release {n} {r['errors'][0][:2]}"
    for x in pool.map(one, jobs):
        if x:
            diffs.append(x)
    print(f"cross-check with the javac of JDK {', '.join(str(n) for n in jdks if 8 <= n < refs.newest)}: {len(jobs)} compiles, {len(diffs)} differences", file=out or sys.stdout)
    return diffs


# ---------------------------------------------------------------- report

def spans(rs) -> str:
    rs, out = sorted(set(rs)), []
    while rs:
        i = 1
        while i < len(rs) and rs[i] == rs[0] + i:
            i += 1
        out.append(f"{rs[0]}" if i == 1 else f"{rs[0]}-{rs[i - 1]}")
        rs = rs[i:]
    return ",".join(out)


def causes(r) -> set[str]:
    """Names the differences of one accepted compile, so that one missing attribute does not hide the rest."""
    out = {v for v in [r["verdict"], *r["also"]] if v == "wrong-output"}
    for d in r["detail"]:
        kind, cls, rest = (d.split(" ", 2) + ["", ""])[:3]
        if kind in ("VERIFY", "LINK"):
            m = re.search(r"([\w.]+(?:Error|Exception))", rest) if kind == "LINK" else re.match(r"\s*\|?\s*([A-Za-z ]+?)(?= in |[:;(@]| \S*[/$(])", rest)
            out.add(f"{kind} {m[1].split('.')[-1].strip() if m else ''}"[:28])
        elif kind in ("MISSING", "EXTRA"):
            what = "class" if rest == "class" else "method" if "(" in rest.split(" ")[0] else "field"
            flags = re.search(r" ([0-9a-f]+)", rest)
            if what == "method" and flags and int(flags[1], 16) & 0x40:
                what = "bridge method"
            elif what != "class" and flags and int(flags[1], 16) & 0x1000:
                what = "synthetic " + what
            out.add(f"{kind} {what}")
        elif kind in ("CLASS", "ATTR"):
            m = re.search(r"redeye\{(.*)\} javac\{(.*)\}$", rest)
            x, y = (dict(re.findall(r"(?:^| )([a-zA-Z]+)(?:=(.*?))?(?= [a-zA-Z]+(?:=|$| )|$)", " " + t.partition(" ")[2])) for t in m.groups())
            names = {k for k in x.keys() | y.keys() if x.get(k) != y.get(k)}
            who = "class" if kind == "CLASS" else "method" if "(" in rest.split(" ")[0] else "field"
            if who == "class":
                names &= {"sig", "deprecated", "synthetic", "rva", "ria", "rvta", "rita", "encl", "host", "members", "permits", "record", "source", "module", "packages", "mainClass", "inner"}
                a, b = (re.sub(r" (sig|deprecated|synthetic|rva|ria|rvta|rita|encl|host|members|permits|record|source|module|packages|mainClass|inner)\b.*", "", t) for t in m.groups())
                if a != b:
                    names.add("version/flags/supertypes")
            elif m[1].split(" ")[0] != m[2].split(" ")[0]:
                names.add("flags")
            out |= {f"{who} {n}" for n in names or {"other"}}
    return out


def table(title, results, key, order=None):
    rows = collections.defaultdict(collections.Counter)
    for r in results:
        v = r["verdict"] if r["verdict"] != "pass" else "ok-accept" if r["javac_ok"] else "ok-reject"
        rows[r[key]][v] += 1
        rows["TOTAL"][v] += 1
    cols = ["ok-accept", "ok-reject"] + FAILS + ["fallback"]
    print(f"\n{title}")
    print(f"  {'':<14}{'results':>8}" + "".join(f"{c:>13}" for c in cols))
    for k in (order or sorted(k for k in rows if k != "TOTAL")) + ["TOTAL"]:
        c = rows[k]
        print(f"  {k:<14}{sum(c.values()):>8}" + "".join(f"{c[x] or '.':>13}" for x in cols))


def report(results, a, newest):
    done = [r for r in results if not r["unverified"]]
    for mode in a.mode:
        rs = [r for r in done if r["mode"] == mode]
        if rs:
            table(f"{mode}, by release (fallback = compiled by javac, proves nothing)", rs, "release", sorted({r["release"] for r in rs}))
            table(f"{mode}, by group", rs, "group")
        u = [r for r in results if r["unverified"] and r["mode"] == mode]
        if u:
            table(f"{mode}, UNVERIFIED releases (no JDK; compared with javac {newest} --enable-preview, not counted)", u, "release")
    acc = [r for r in done if r["tier"] == "native" and "code" in r]
    if acc:
        s = [sum(r[k][i] for r in acc) for k in ("code", "lines") for i in (0, 1)]
        print(f"\nnative, both accept: methods with javac's exact instructions {s[0]}/{s[1]}, exact line numbers {s[2]}/{s[3]}; "
              f"results with a soft (INNERREF, SYNTH) difference {sum(bool(r['soft']) for r in acc)}/{len(acc)}")
    rej = [r for r in done if "same_message" in r]
    if rej:
        print(f"native, both reject: same first message {sum(r['same_message'] for r in rej)}/{len(rej)}, same list of error lines {sum(r['same_lines'] for r in rej)}/{len(rej)}")

    why = collections.defaultdict(lambda: [0, 0, ""])
    for r in done:
        if r["javac_ok"] and r["exit"] == 0 and r["tier"] == "native":
            cs = causes(r)
            for c in cs:
                w = why[c]
                w[0] += 1
                w[1] += len(cs) == 1
                w[2] = w[2] or r["case"]
    if why:
        print(f"\nboth accept, what differs     {'results':>9}{'the only difference':>21}   for example")
        for c, (n, only, ex) in sorted(why.items(), key=lambda t: -t[1][0])[:None if a.verbose else 30]:
            print(f"  {c:<28}{n:>9}{only:>21}   {ex}")

    groups = collections.defaultdict(list)
    for r in results:
        if r["verdict"] in FAILS:
            groups[r["unverified"], FAILS.index(r["verdict"]), r["case"], re.sub(r"\d+", "#", r["detail"][0])[:160]].append(r)
    last = None
    shown = collections.Counter()
    for (unv, v, case, _), rs in sorted(groups.items(), key=lambda t: t[0]):
        if (unv, v) != last:
            last = (unv, v)
            print(f"\n{'UNVERIFIED ' if unv else ''}{FAILS[v]}: {MEANING[FAILS[v]]}")
        shown[last] += 1
        if not a.verbose and shown[last] > a.limit:
            if shown[last] == a.limit + 1:
                print("  ... more with -v")
            continue
        by = collections.defaultdict(set)
        for r in rs:
            by[r["mode"]].add(r["release"])
        where = " ".join(f"{m}:{spans(s)}" for m, s in sorted(by.items()))
        d = rs[-1]["detail"]
        print(f"  {case} [{where}] {d[0][:1000 if a.verbose else 260]}")
        if a.verbose:
            for x in d[1:12]:
                print(f"      {x[:1000]}")
            for x in rs[-1].get("codediff", []):
                print(f"      {x}")
    if a.verbose:
        why = collections.Counter((r["mode"], (r["detail"] or ["no reason given"])[0]) for r in results if r["verdict"] == "fallback")
        if why:
            print("\nfallback reasons")
            for (m, w), n in why.most_common():
                print(f"  {n:>5} {m} {w}")


# ---------------------------------------------------------------- main

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--only", action="append", default=[], help="group, case id, glob or substring; repeatable, or comma separated")
    p.add_argument("--release", default="", help="like 8,11,17-21 (default 8-25)")
    p.add_argument("--mode", default="cli,worker", help="cli, worker, or javac: judge the reference against itself to test this harness")
    p.add_argument("--exe", type=Path, default=TOOLS.parent / "build/redeye", help="copied before use")
    p.add_argument("--cases", type=Path, default=TOOLS / "parity_cases")
    p.add_argument("--json", type=Path, help="write every result here (- for stdout)")
    p.add_argument("--strict", action="store_true", help="also fail on soft kinds, message text, and instructions or line tables that differ")
    p.add_argument("--code", action="store_true", help="with -v: print the instructions of methods that differ from javac's")
    p.add_argument("--require-native", action="store_true", help="a fallback is a failure")
    p.add_argument("--real-fallback", action="store_true", help="run fallbacks again with the real JDK and compare with javac")
    p.add_argument("--check-corpus", action="store_true", help="only check the cases with javac")
    p.add_argument("--cross-check", action="store_true", help="also compare the reference with each installed JDK's own javac")
    p.add_argument("-j", type=int, default=os.cpu_count() or 4)
    p.add_argument("--timeout", type=float, default=20, help="seconds for one redeye compile")
    p.add_argument("--limit", type=int, default=25, help="mismatches listed for each verdict without -v")
    p.add_argument("-v", "--verbose", action="store_true")
    a = p.parse_args()
    a.mode = [m for m in a.mode.split(",") if m]
    if not set(a.mode) <= {"cli", "worker", "javac"}:
        die(f"unknown mode in {a.mode}")
    a.only = [o for x in a.only for o in x.split(",") if o]
    rels = []
    for part in a.release.split(",") if a.release else [f"{RELEASES[0]}-{RELEASES[-1]}"]:
        lo, _, hi = part.partition("-")
        rels += range(int(lo), int(hi or lo) + 1)
    rels = sorted(set(rels))

    t0 = time.perf_counter()
    jdks = find_jdks()
    newest = max(jdks, default=0)
    if newest < 24:
        die("needs a JDK 24 or later (java.lang.classfile)")
    home = jdks[newest]
    cases = load_cases(a.cases, a.only)
    if not cases:
        die("no case matches")
    out = sys.stderr if str(a.json) == "-" else sys.stdout
    print(f"reference: javac {newest} ({home}); {len(cases)} cases, releases {spans(rels)}, {'+'.join(a.mode)}", file=out)
    for r in rels:
        if r > newest:
            print(f"release {r}: UNVERIFIED, no JDK {r} installed", file=out)

    server = JavaServer(home, a.j)
    tmp = Path(tempfile.mkdtemp(prefix="redeye-parity-"))
    drivers = {}
    try:
        with cf.ThreadPoolExecutor(a.j) as pool, cf.ThreadPoolExecutor(1) as one:
            refs = References(server, newest)
            broken = check_corpus(cases, refs, pool)
            for b in broken:
                print(f"CORPUS {b}", file=out)
            cross_diffs = []
            if a.cross_check:
                cross_diffs = cross_check(cases, refs, jdks, pool, out=out)
                for x in cross_diffs:
                    print(f"  {x}", file=out)
            t1 = time.perf_counter()
            cross_note = f", {len(cross_diffs)} cross-check diff{'s' if len(cross_diffs) != 1 else ''}" if a.cross_check else ""
            print(f"corpus: {'BROKEN' if broken or cross_diffs else 'as declared'}, {refs.computed} references computed{cross_note}, {t1 - t0:.1f}s", file=out)
            if a.check_corpus:
                return 2 if broken or cross_diffs else 0

            if not a.exe.exists():
                die(f"{a.exe} does not exist")
            exe = tmp / "redeye"
            shutil.copy2(a.exe, exe)
            stub = StubHelper(home, tmp)
            drivers = {m: Javac(refs, cases) if m == "javac" else {"cli": Cli, "worker": Worker}[m](exe, stub.env, tmp, a.timeout) for m in a.mode}
            keep = a.code or a.real_fallback

            def job(c, rel, mode, i):
                o = drivers[mode].compile(c.files, rel, f"{i}")
                return o, pool.submit(finish, c, rel, mode, o)

            def finish(c, rel, mode, o):
                r = judge(c, rel, mode, o, refs.get(c, rel), server, a)
                if not keep and mode != "javac":
                    shutil.rmtree(o.jar.parent, ignore_errors=True)
                return r

            # release by release: the worker keeps the class index of one release
            work = [(c, rel, m) for rel in rels for c in cases for m in a.mode]
            futs = [(one if m == "worker" else pool).submit(job, c, rel, m, i) for i, (c, rel, m) in enumerate(work)]
            results = [f.result()[1] for f in futs]
            results = [f.result() for f in results]

            if a.real_fallback:
                env = {**os.environ, "JAVA_HOME": str(home), "XDG_CACHE_HOME": str(CACHE / "xdg")}
                real = {m: {"cli": Cli, "worker": Worker}[m](exe, env, tmp, 60) for m in a.mode}
                drivers.update({f"real-{m}": d for m, d in real.items()})
                fb = [(w, r) for w, r in zip(work, results) if r["verdict"] == "fallback" and not r["unverified"]]
                diffs = list(pool.map(lambda t: real_fallback(t[0][0], t[0][1], real[t[0][2]].compile(t[0][0].files, t[0][1], "real" + "-".join(map(str, (t[0][0].group, t[0][0].name, t[0][1])))), refs.get(*t[0][:2])), fb))
                print(f"real fallback: {len(fb)} results, {sum(d is not None for d in diffs)} differ from javac")
                for (w, r), d in zip(fb, diffs):
                    if d is not None:
                        r["real_fallback"] = d
                        print(f"  {w[0].id}@{w[1]} {w[2]}: {d}")
    finally:
        for d in drivers.values():
            d.close()
        server.close()
        shutil.rmtree(tmp, ignore_errors=True)

    if a.json:
        blob = json.dumps({
            "reference": newest,
            "unverified": [r for r in rels if r > newest],
            "corpus_errors": broken,
            "cross_check_errors": cross_diffs,
            "results": results,
        }, indent=1)
        print(blob) if str(a.json) == "-" else a.json.write_text(blob)
    if str(a.json) != "-":
        report(results, a, newest)
    failed = [r for r in results if not r["unverified"] and (r["verdict"] in FAILS or "real_fallback" in r or a.require_native and r["verdict"] == "fallback")]
    worker = drivers.get("worker")
    n = sum(not r["unverified"] for r in results)
    print(f"\n{len(failed)} mismatches in {n} results ({sum(r['verdict'] == 'fallback' for r in results if not r['unverified'])} fallbacks, "
          f"{sum(r['unverified'] for r in results)} unverified){f', worker restarted {worker.restarts} times' if worker and worker.restarts else ''}; {time.perf_counter() - t0:.1f}s", file=out)
    return 2 if broken or cross_diffs else 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
