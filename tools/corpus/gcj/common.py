"""Shared path, JDK, argfile, and timing helpers for the GCJ corpus harness.

Environment variables:
  REDEYE_WORK  Work directory (default: ~/redeye-work)
  GCJ_DIR      Google Cloud Java harness directory (default: $REDEYE_WORK/gcj)
  GCJ_REPO     Checkout path of googleapis/google-cloud-java
               (default: $GCJ_DIR/google-cloud-java if present, else $GCJ_DIR/repo)
  JAVA_HOME    JDK to use (default: auto-detect JDK 24, then newest installed JDK)
  MAVEN_BASE   Maven repository base URL
               (default: https://maven-central.storage-download.googleapis.com/maven2/)
"""
from __future__ import annotations

import glob
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time


DEFAULT_MAVEN_BASE = "https://maven-central.storage-download.googleapis.com/maven2/"


def work_dir() -> pathlib.Path:
    return pathlib.Path(os.environ.get("REDEYE_WORK", os.path.expanduser("~/redeye-work")))


def gcj_dir() -> pathlib.Path:
    return pathlib.Path(os.environ.get("GCJ_DIR", str(work_dir() / "gcj")))


def repo_dir() -> pathlib.Path:
    override = os.environ.get("GCJ_REPO")
    if override:
        return pathlib.Path(override)
    g = gcj_dir()
    candidate = g / "google-cloud-java"
    if candidate.is_dir():
        return candidate
    return g / "repo"


def empty_dir() -> pathlib.Path:
    p = work_dir() / "empty"
    p.mkdir(parents=True, exist_ok=True)
    return p


def maven_base() -> str:
    base = os.environ.get("MAVEN_BASE", DEFAULT_MAVEN_BASE)
    return base if base.endswith("/") else base + "/"


def detect_java_home() -> pathlib.Path:
    env = os.environ.get("JAVA_HOME")
    if env and (pathlib.Path(env) / "bin" / "javac").exists():
        return pathlib.Path(env)
    pats = [
        "~/.local-jdks/*/Contents/Home",
        "~/.local-jdks/*/*/Contents/Home",
        "~/.local-jdks/*",
        "/Library/Java/JavaVirtualMachines/*/Contents/Home",
        "/usr/lib/jvm/*",
    ]
    found: list[tuple[int, pathlib.Path]] = []
    for pat in pats:
        for h in sorted(glob.glob(os.path.expanduser(pat))):
            p = pathlib.Path(h)
            rel = p / "release"
            if not rel.is_file() or not (p / "bin" / "javac").exists():
                continue
            m = re.search(r'^JAVA_VERSION="([^"]+)"', rel.read_text(errors="replace"), re.M)
            if m:
                parts = re.findall(r"\d+", m.group(1))
                if not parts:
                    continue
                ver = int(parts[1]) if parts[0] == "1" and len(parts) > 1 else int(parts[0])
                if ver == 24:
                    return p
                found.append((ver, p))
    if found:
        found.sort(key=lambda x: x[0], reverse=True)
        return found[0][1]
    javac = shutil.which("javac")
    if javac:
        return pathlib.Path(javac).resolve().parent.parent
    sys.exit("gcj harness: could not locate JDK (set JAVA_HOME)")


def write_cp_argfile(path: str | pathlib.Path, cp: str) -> str:
    """Write a javac/redeye @argfile for -cp to avoid Linux MAX_ARG_STRLEN limits."""
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    cp_clean = cp.strip().replace("\n", "")
    if not cp_clean:
        cp_clean = str(empty_dir())
    if any(ch in cp_clean for ch in (" ", "\t", '"', "'", "\\")):
        escaped = cp_clean.replace("\\", "\\\\").replace('"', '\\"')
        body = f'-cp\n"{escaped}"\n'
    else:
        body = f"-cp\n{cp_clean}\n"
    p.write_text(body, encoding="utf-8")
    return "@" + str(p)


def write_files_argfile(path: str | pathlib.Path, files: list[str]) -> str:
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(files) + ("\n" if files else ""), encoding="utf-8")
    return "@" + str(p)


def timed_run(
    cmd: list[str],
    cwd: str | pathlib.Path | None = None,
    java_home: pathlib.Path | None = None,
    extra_env: dict[str, str] | None = None,
    timeout: int | None = None,
) -> tuple[int, str, str, dict]:
    """Run cmd and return (rc, stderr, stdout, stats) with cross-platform CPU and RSS."""
    env = dict(os.environ)
    if java_home is not None:
        env["JAVA_HOME"] = str(java_home)
    env.setdefault("REDEYE_TRACE", "1")
    if extra_env:
        env.update(extra_env)

    t0 = time.monotonic()
    foot_mb = 0
    if sys.platform == "darwin" and os.path.exists("/usr/bin/time"):
        wrapped = ["/usr/bin/time", "-l", *cmd]
        proc = subprocess.Popen(
            wrapped, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd, env=env
        )
        out_b, err_b = proc.communicate(timeout=timeout)
        wall = time.monotonic() - t0
        err = err_b.decode("utf-8", "replace")
        out = out_b.decode("utf-8", "replace")
        u = re.search(r"([\d.]+)\s+real\s+([\d.]+)\s+user\s+([\d.]+)\s+sys", err)
        mr = re.search(r"(\d+)\s+maximum resident", err)
        mf = re.search(r"(\d+)\s+peak memory foot", err)
        cpu = round(float(u.group(2)) + float(u.group(3)), 2) if u else 0.0
        wall_s = float(u.group(1)) if u else round(wall, 3)
        rss_mb = (int(mr.group(1)) >> 20) if mr else 0
        foot_mb = (int(mf.group(1)) >> 20) if mf else 0
        err_clean = err[: u.start()] if u else err
        return proc.returncode, err_clean, out, dict(s=wall_s, cpu=cpu, rss=rss_mb, foot=foot_mb)

    proc = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd, env=env
    )
    out_chunks: list[bytes] = []
    err_chunks: list[bytes] = []
    import selectors

    sel = selectors.DefaultSelector()
    assert proc.stdout is not None and proc.stderr is not None
    sel.register(proc.stdout, selectors.EVENT_READ, out_chunks)
    sel.register(proc.stderr, selectors.EVENT_READ, err_chunks)
    deadline = (t0 + timeout) if timeout is not None else None
    try:
        while sel.get_map():
            wait = (deadline - time.monotonic()) if deadline is not None else None
            if wait is not None and wait <= 0:
                proc.kill()
                raise subprocess.TimeoutExpired(cmd, timeout or 0)
            for key, _mask in sel.select(wait):
                data = os.read(key.fd, 65536)
                if not data:
                    sel.unregister(key.fileobj)
                else:
                    key.data.append(data)
        _pid, status, ru = os.wait4(proc.pid, 0)
    finally:
        sel.close()
        proc.stdout.close()
        proc.stderr.close()

    wall = time.monotonic() - t0
    rc = os.waitstatus_to_exitcode(status)
    cpu = round(ru.ru_utime + ru.ru_stime, 2)
    rss_divisor = (1024 * 1024) if sys.platform == "darwin" else 1024
    rss_mb = int(ru.ru_maxrss // rss_divisor)
    err = b"".join(err_chunks).decode("utf-8", "replace")
    out = b"".join(out_chunks).decode("utf-8", "replace")
    return rc, err, out, dict(s=round(wall, 3), cpu=cpu, rss=rss_mb, foot=foot_mb)
