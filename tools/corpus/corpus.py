#!/usr/bin/env python3
"""Parameterized corpus harness for redeye byte-equality testing against javac.

Subcommands:
  sync   Clone or update all repos in repos.tsv at their exact revisions.
  cp     Build a deduplicated classpath file from ~/.m2 and ~/.gradle caches.
  ref    Generate javac reference .class outputs (resumable per repo).
  rd     Run redeye on every repo with a reference and compare .class bytes.

Environment variables:
  REDEYE_WORK  Work directory for repos, classpath, and outputs (default: ~/redeye-work)
  JAVA_HOME    JDK to use (default: auto-detect JDK 24 if sufficient, else highest JDK >= --release)
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import glob
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_TSV = HERE / "repos.tsv"
SKIP = re.compile(
    r"/(test|tests|androidTest|testFixtures|jmh|it|integration-test|integrationTest|"
    r"test-[a-z-]+|testData|testdata|test_data|resources|examples?|samples?|"
    r"java-templates|archetype-resources|build|target)/"
)
ERR = re.compile(r"^(/[^:]+\.java):(\d+): error: (.*)$", re.M)


def _jdk_major(home: pathlib.Path) -> int | None:
    rel = home / "release"
    if not rel.is_file():
        return None
    m = re.search(r'^JAVA_VERSION="([^"]+)"', rel.read_text(errors="replace"), re.M)
    if not m:
        return None
    parts = re.findall(r"\d+", m.group(1))
    if not parts:
        return None
    return int(parts[1]) if parts[0] == "1" and len(parts) > 1 else int(parts[0])


def detect_java_home(min_release: int = 0) -> pathlib.Path:
    env = os.environ.get("JAVA_HOME")
    if env and (pathlib.Path(env) / "bin" / "javac").exists():
        p = pathlib.Path(env)
        if min_release > 0:
            ver = _jdk_major(p)
            if ver is not None and ver < min_release:
                print(
                    f"corpus.py: JAVA_HOME={p} is JDK {ver}, "
                    f"which is older than required --release {min_release}",
                    file=sys.stderr,
                )
                sys.exit(2)
        return p
    pats = [
        "~/.local-jdks/*/Contents/Home",
        "~/.local-jdks/*/*/Contents/Home",
        "~/.local-jdks/*/*",
        "~/.local-jdks/*",
        "/Library/Java/JavaVirtualMachines/*/Contents/Home",
        "/usr/lib/jvm/*",
    ]
    found: list[tuple[int, pathlib.Path]] = []
    for pat in pats:
        for h in sorted(glob.glob(os.path.expanduser(pat))):
            p = pathlib.Path(h)
            if not (p / "bin" / "javac").exists():
                continue
            ver = _jdk_major(p)
            if ver is None:
                continue
            if ver == 24 and min_release <= 24:
                return p
            found.append((ver, p))
    if found:
        eligible = [(ver, p) for ver, p in found if ver >= min_release]
        if eligible:
            eligible.sort(key=lambda x: x[0], reverse=True)
            return eligible[0][1]
        found.sort(key=lambda x: x[0], reverse=True)
        return found[0][1]
    javac = shutil.which("javac")
    if javac:
        return pathlib.Path(javac).resolve().parent.parent
    sys.exit("corpus.py: could not locate JDK (set JAVA_HOME)")


def work_paths() -> tuple[pathlib.Path, pathlib.Path, pathlib.Path, pathlib.Path, pathlib.Path]:
    work = pathlib.Path(os.environ.get("REDEYE_WORK", os.path.expanduser("~/redeye-work")))
    return work, work / "repos", work / "corpus" / "out", work / "empty", work / "corpus" / "cp"


def load_tsv(tsv_path: pathlib.Path) -> list[tuple[str, str, str, int, int]]:
    rows = []
    for line in tsv_path.read_text().splitlines()[1:]:
        if not line.strip():
            continue
        name, url, rev, rel, files = line.split("\t")
        rows.append((name, url, rev, int(rel), int(files)))
    return rows


def sync_one(row: tuple[str, str, str, int, int], repos_dir: pathlib.Path) -> tuple[str, str, str]:
    name, url, rev, _rel, _files = row
    p = repos_dir / name
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    if (p / ".git").is_dir():
        cur = subprocess.run(["git", "-C", str(p), "rev-parse", "HEAD"], capture_output=True, text=True)
        if cur.returncode == 0 and cur.stdout.strip() == rev:
            return (name, "ok-cached", "")
    else:
        p.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(["git", "-C", str(p), "init", "-q"], capture_output=True, text=True, env=env)
        if r.returncode != 0:
            return (name, "fail-init", r.stderr.strip()[:120])
        subprocess.run(["git", "-C", str(p), "remote", "add", "origin", url], capture_output=True, text=True, env=env)
    r = subprocess.run(["git", "-C", str(p), "fetch", "-q", "--depth", "1", "origin", rev], capture_output=True, text=True, env=env, timeout=180)
    if r.returncode != 0:
        r = subprocess.run(["git", "-C", str(p), "fetch", "-q", "origin"], capture_output=True, text=True, env=env, timeout=300)
        if r.returncode != 0:
            last = r.stderr.strip().splitlines()[-1][:140] if r.stderr.strip() else f"rc={r.returncode}"
            return (name, "fail-fetch", last)
    r = subprocess.run(["git", "-C", str(p), "checkout", "-q", "--force", rev], capture_output=True, text=True, env=env, timeout=60)
    if r.returncode != 0:
        r2 = subprocess.run(["git", "-C", str(p), "checkout", "-q", "--force", "FETCH_HEAD"], capture_output=True, text=True, env=env, timeout=60)
        if r2.returncode != 0:
            return (name, "fail-checkout", r.stderr.strip()[:140])
    cur = subprocess.run(["git", "-C", str(p), "rev-parse", "HEAD"], capture_output=True, text=True)
    if cur.stdout.strip() != rev:
        return (name, "fail-rev", f"got {cur.stdout.strip()[:12]} want {rev[:12]}")
    return (name, "ok-cloned", "")


def build_jars_cp() -> str:
    best: dict[str, tuple[list[int], str]] = {}
    for root in ("~/.m2/repository", "~/.gradle/caches/modules-2/files-2.1"):
        base = os.path.expanduser(root)
        if not os.path.isdir(base):
            continue
        for p in glob.glob(base + "/**/*.jar", recursive=True):
            b = os.path.basename(p)
            if re.search(r"(sources|javadoc|tests|-android)\.jar$|^gwt-|^guava-gwt-", b):
                continue
            m = re.match(r"(.+?)-(\d[\w.+-]*)\.jar$", b)
            k, v = (m.group(1), m.group(2)) if m else (b, "0")
            key = [int(x) if x.isdigit() else -1 for x in re.split(r"[.\-+_]", v)]
            if k not in best or key > best[k][0]:
                best[k] = (key, p)
    return ":".join(sorted(p for _, p in best.values()))


def sources(p: pathlib.Path) -> list[str]:
    out = []
    plen = len(str(p))
    for d, ds, fs in os.walk(p):
        ds[:] = [x for x in ds if not x.startswith(".")]
        for f in fs:
            if f.endswith(".java") and f not in ("module-info.java", "package-info.java"):
                q = os.path.join(d, f)
                if not SKIP.search(q[plen:]) and " " not in q:
                    out.append(q)
    return sorted(out)


def write_cp_argfile(path: pathlib.Path, cp: str, empty_dir: pathlib.Path | None = None) -> pathlib.Path:
    """Pass -cp via @argfile to stay under Linux MAX_ARG_STRLEN (128 KiB per argv entry)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    cp_clean = cp.strip().replace("\r", "").replace("\n", "")
    if not cp_clean:
        if empty_dir is None:
            path.write_text('-cp\n""\n', encoding="utf-8")
            return path
        cp_clean = str(empty_dir)
    if cp_clean.startswith("@") or any(ch.isspace() or ch in ('"', "'", "\\", "#") for ch in cp_clean):
        escaped = cp_clean.replace("\\", "\\\\").replace('"', '\\"')
        body = f'-cp\n"{escaped}"\n'
    else:
        body = f"-cp\n{cp_clean}\n"
    path.write_text(body, encoding="utf-8")
    return path


def make_ref(
    name: str, repo_path: pathlib.Path, out_dir: pathlib.Path, empty_dir: pathlib.Path,
    java_home: pathlib.Path, cp: str, rel: int, force: bool = False,
    javac_xmx: str = "2g",
) -> dict:
    o = out_dir / name
    ref_json = o / "ref.json"
    if not force and ref_json.exists():
        return json.loads(ref_json.read_text())
    shutil.rmtree(o, ignore_errors=True)
    o.mkdir(parents=True, exist_ok=True)
    empty_dir.mkdir(parents=True, exist_ok=True)
    fs = sources(repo_path)
    total = len(fs)
    why = ""
    rounds = 0
    t0 = time.time()
    javac = str(java_home / "bin" / "javac")
    cp_arg = write_cp_argfile(o / "cp.arg", cp, empty_dir=empty_dir)
    while fs and rounds < 60 and time.time() - t0 < 900:
        rounds += 1
        (o / "files").write_text("\n".join(fs) + "\n")
        shutil.rmtree(o / "ref", ignore_errors=True)
        try:
            r = subprocess.run(
                [
                    javac, f"-J-Xmx{javac_xmx}", "-nowarn", "-proc:none", "-implicit:none",
                    "-encoding", "UTF-8", "-Xmaxerrs", "100000",
                    "--release", str(rel), "@" + str(cp_arg),
                    "-sourcepath", str(empty_dir),
                    "-d", str(o / "ref"),
                    "@" + str(o / "files"),
                ],
                capture_output=True, timeout=600,
            )
        except subprocess.TimeoutExpired:
            why = "javac timeout"
            fs = []
            break
        t = (r.stdout + r.stderr).decode("utf-8", "replace")
        if r.returncode == 0:
            break
        bad = {m.group(1) for m in ERR.finditer(t)}
        (o / "javac.log").write_text(t[:200000])
        keep = [f for f in fs if f not in bad]
        if len(keep) == len(fs):
            lines = [x for x in t.strip().splitlines() if x.strip()]
            why = ("javac: " + lines[-1][:100]) if lines else "javac failed"
            fs = []
            break
        fs = keep
    else:
        if fs:
            why = "did not settle"
            fs = []
    n = sum(len([x for x in f if x.endswith(".class")]) for _, _, f in os.walk(o / "ref")) if fs else 0
    res = dict(repo=name, total=total, files=len(fs), classes=n, why=why, rounds=rounds, rel=rel, secs=round(time.time() - t0, 1))
    ref_json.write_text(json.dumps(res))
    return res


def tree_sha1(d: pathlib.Path) -> dict[str, bytes]:
    r: dict[str, bytes] = {}
    if not d.is_dir():
        return r
    base = str(d)
    blen = len(base)
    for a, _, fs in os.walk(base):
        for f in fs:
            if not f.endswith(".class"):
                continue
            p = os.path.join(a, f)
            with open(p, "rb") as fh:
                r[p[blen:]] = hashlib.sha1(fh.read()).digest()
    return r


def run_rd_one(
    name: str, out_dir: pathlib.Path, java_home: pathlib.Path, exe: str, cp: str,
    empty_dir: pathlib.Path | None = None,
) -> dict | None:
    o = out_dir / name
    ref_json = o / "ref.json"
    if not ref_json.exists():
        return None
    i = json.loads(ref_json.read_text())
    if not i["files"]:
        return None
    d = o / "rd"
    shutil.rmtree(d, ignore_errors=True)
    if empty_dir is not None:
        empty_dir.mkdir(parents=True, exist_ok=True)
    cp_arg = write_cp_argfile(o / "cp.arg", cp, empty_dir=empty_dir)
    env = dict(os.environ, JAVA_HOME=str(java_home), REDEYE_TRACE="1")
    t0 = time.time()
    timed_out = False
    try:
        r = subprocess.run(
            [exe, "--verbose", "-nowarn", "-proc:none", "--release", str(i["rel"]), "@" + str(cp_arg), "-d", str(d), "@" + str(o / "files")],
            env=env, capture_output=True, cwd=str(o), timeout=600,
        )
        rc: int | None = r.returncode
        err = r.stderr.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        rc = None
        timed_out = True
        err = ""
    dt = time.time() - t0
    tier = [l.split("tier=")[1] for l in err.splitlines() if l.startswith("[redeye] tier=") and "reason=" not in l]
    why = [l for l in err.splitlines() if "-> Normal" in l]
    a, b = tree_sha1(o / "ref"), tree_sha1(d)
    diff = sorted(k for k in a if a[k] != b.get(k))
    extra = sorted(k for k in b if k not in a)
    tier_s = ",".join(tier)
    last_tier = tier[-1] if tier else ""
    is_crash = timed_out or rc != 0
    is_mixed = (not is_crash) and last_tier.startswith("Hottest+")
    is_hottest = (not is_crash) and last_tier == "Hottest"
    is_normal = (not is_crash) and (not is_hottest) and (not is_mixed)
    if is_mixed:
        try:
            k_javac = int(last_tier.rsplit("=", 1)[1])
        except ValueError:
            k_javac = i["files"]
    elif is_hottest:
        k_javac = 0
    else:
        k_javac = i["files"]
    return dict(
        repo=name, rc=rc, timed_out=timed_out, tier=tier_s, files=i["files"], classes=len(a),
        secs=round(dt, 2), differ=len(diff), extra=len(extra),
        diff_classes=diff[:10], extra_classes=extra[:10],
        files_native=i["files"] - k_javac, files_javac=k_javac,
        hottest=is_hottest, mixed=is_mixed, normal=is_normal,
        identical=(not is_crash and not diff and not extra),
        why=(why[0][-130:] if why else ""),
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["sync", "cp", "ref", "rd"])
    ap.add_argument("--tsv", type=pathlib.Path, default=DEFAULT_TSV)
    ap.add_argument("--exe", default="")
    ap.add_argument("-j", type=int, default=4)
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--javac-xmx", default="2g", help="JVM max heap size passed to javac as -J-Xmx<size> (default: 2g)")
    ap.add_argument("--json-out", default="")
    a = ap.parse_args()

    _work, repos_dir, out_dir, empty_dir, cp_file = work_paths()
    rows = load_tsv(a.tsv)
    if a.only:
        want = set(a.only.split(","))
        rows = [r for r in rows if r[0] in want]

    if a.cmd == "sync":
        repos_dir.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        ok = 0
        fails = []
        with cf.ThreadPoolExecutor(max(a.j, 4)) as ex:
            futs = {ex.submit(sync_one, row, repos_dir): row for row in rows}
            for i, f in enumerate(cf.as_completed(futs), 1):
                try:
                    name, st, msg = f.result()
                except Exception as e:
                    name, st, msg = futs[f][0], "fail-exc", str(e)[:140]
                if st.startswith("ok"):
                    ok += 1
                else:
                    fails.append((name, st, msg))
                    print(f"FAIL {name}: {st} {msg}", flush=True)
                if i % 25 == 0 or i == len(rows):
                    print(f"[{i}/{len(rows)}] ok={ok} fail={len(fails)} elapsed={time.time()-t0:.1f}s", flush=True)
        sys.exit(1 if fails else 0)

    if a.cmd == "cp":
        cp = build_jars_cp()
        cp_file.parent.mkdir(parents=True, exist_ok=True)
        cp_file.write_text(cp + "\n")
        print(f"Wrote {cp_file} with {len([x for x in cp.split(':') if x])} jars ({len(cp)} bytes)")
        return

    exe = ""
    if a.cmd == "rd":
        if not a.exe:
            ap.error("--exe required for rd")
        exe = os.path.abspath(a.exe)
        if not os.path.isfile(exe) or not os.access(exe, os.X_OK):
            sys.exit(f"corpus.py: executable not found or not executable: {exe}")

    min_release = max((rel for _, _, _, rel, _ in rows), default=0)
    java_home = detect_java_home(min_release=min_release)
    out_dir.mkdir(parents=True, exist_ok=True)
    if not cp_file.exists() or (a.force and a.cmd == "ref"):
        cp = build_jars_cp()
        cp_file.parent.mkdir(parents=True, exist_ok=True)
        cp_file.write_text(cp + "\n")
    else:
        cp = cp_file.read_text().strip()
    print(f"Using cp: {len([x for x in cp.split(':') if x])} jars, JAVA_HOME={java_home}", flush=True)

    if a.cmd == "ref":
        t0 = time.time()
        ok_repos = tot_files = tot_classes = 0
        with cf.ThreadPoolExecutor(a.j) as ex:
            futs = [
                ex.submit(make_ref, name, repos_dir / name, out_dir, empty_dir, java_home, cp, rel, a.force, a.javac_xmx)
                for name, _, _, rel, _ in rows
                if (repos_dir / name).is_dir()
            ]
            for f in cf.as_completed(futs):
                r = f.result()
                if r["files"]:
                    ok_repos += 1
                    tot_files += r["files"]
                    tot_classes += r["classes"]
                print(f"{r['repo']:32} {r['files']:5}/{r['total']:5} files {r['classes']:6} classes {r['rounds']:3} rounds {r['secs']:5.1f}s {r['why']}", flush=True)
        print(f"REF DONE: {ok_repos}/{len(rows)} repos, {tot_files} files, {tot_classes} classes in {time.time()-t0:.1f}s", flush=True)
        return

    t0 = time.time()
    results = []
    with cf.ThreadPoolExecutor(a.j) as ex:
        futs = [ex.submit(run_rd_one, name, out_dir, java_home, exe, cp, empty_dir) for name, _, _, _, _ in rows]
        for f in cf.as_completed(futs):
            r = f.result()
            if r is not None:
                results.append(r)
    results.sort(key=lambda r: r["repo"])
    for r in results:
        mark = f" DIFF={r['diff_classes'][:3]} EXTRA={r['extra_classes'][:3]}" if (r["differ"] or r["extra"]) else ""
        rc_s = "TIMEOUT" if r["timed_out"] else str(r["rc"])
        print(f"{r['repo']:28} rc={rc_s} {r['tier']:12} files={r['files']:5} {r['secs']:6.2f}s differ={r['differ']:3} extra={r['extra']:3}{mark} {r['why']}", flush=True)

    h_all = sum(r["hottest"] for r in results)
    h_id = sum(r["hottest"] and r["identical"] for r in results)
    m_all = sum(r["mixed"] for r in results)
    m_id = sum(r["mixed"] and r["identical"] for r in results)
    n_all = sum(r["normal"] for r in results)
    crash_repos = [r["repo"] for r in results if r["timed_out"] or r["rc"] != 0]
    crashes = len(crash_repos)
    fn = sum(r["files_native"] for r in results)
    fj = sum(r["files_javac"] for r in results)
    tot_f = fn + fj
    diff_repos = [r["repo"] for r in results if not r["identical"]]
    diff_cls = sum(r["differ"] for r in results)
    extra_cls = sum(r["extra"] for r in results)
    print("\n=== SUMMARY ===")
    print(f"All native (Hottest):           {h_all:4} repos, {h_id:4} identical")
    print(f"Mixed (Hottest + javac):        {m_all:4} repos, {m_id:4} identical")
    print(f"All by javac (Normal):          {n_all:4} repos (not evidence)")
    print(f"Crashes / timeouts:             {crashes:4} repos" + (f" {crash_repos}" if crash_repos else ""))
    print(f"Total repos compared:           {len(results):4}")
    print(f"Files native / total:           {fn}/{tot_f} ({(100*fn/tot_f if tot_f else 0):.1f}%), to javac: {fj}")
    print(f"Classes differ / extra:         {diff_cls} / {extra_cls}")
    print(f"Repos with differences:         {diff_repos}")
    print(f"Elapsed:                        {time.time()-t0:.1f}s")
    if a.json_out:
        pathlib.Path(a.json_out).write_text(json.dumps(dict(
            summary=dict(
                hottest=h_all, hottest_identical=h_id,
                mixed=m_all, mixed_identical=m_id,
                normal=n_all, crashes=crashes,
                total_repos=len(results),
                files_native=fn, files_javac=fj,
                classes_differ=diff_cls, classes_extra=extra_cls,
                diff_repos=diff_repos,
                crash_repos=crash_repos,
            ),
            results=results,
        ), indent=2) + "\n")
    sys.exit(1 if (diff_repos or crashes) else 0)


if __name__ == "__main__":
    main()
