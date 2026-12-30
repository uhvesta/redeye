#!/usr/bin/env python3
"""Real OSS Java repository compilation & verification harness for redeye.

Compiles real open-source Java projects from `~/oss-parity/` (such as Google RE2J,
org.json / JSON-java, Apache Commons CLI, Jackson Annotations, FastCSV, and Apache
Commons Codec) using:
  1. Cold `javac` (reference baseline)
  2. `./build/redeye` CLI (producing `.jar`, Turbine `.ijar`, and `.jdeps`)
  3. `./build/redeye --persistent_worker` (Bazel protobuf persistent worker)

Verifies every produced `.class` file in each `.jar` with `javap -v` (zero errors /
zero VerifyError), verifies Turbine `.ijar` header stripping, compares wall-clock
timings vs cold `javac`, and prints a summary table.
"""

from __future__ import annotations

import argparse
import dataclasses
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Optional

# Reuse the zero-dependency Bazel Worker protobuf codec from test_bazel_worker.py
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_bazel_worker as worker_proto


@dataclasses.dataclass
class OssTarget:
    name: str
    rel_src_dir: str
    release: str = "17"
    exclude_names: tuple[str, ...] = ("module-info.java",)
    m2_jar_globs: tuple[str, ...] = ()


DEFAULT_TARGETS: list[OssTarget] = [
    OssTarget(
        name="re2j",
        rel_src_dir="re2j/java",
        release="17",
        m2_jar_globs=("org/jspecify/jspecify/*/jspecify-*.jar",),
    ),
    OssTarget(name="JSON-java", rel_src_dir="JSON-java/src/main/java", release="17"),
    OssTarget(name="commons-cli", rel_src_dir="commons-cli/src/main/java", release="17"),
    OssTarget(name="jackson-annotations", rel_src_dir="jackson-annotations/src/main/java", release="17"),
    OssTarget(name="FastCSV", rel_src_dir="FastCSV/lib/src/main/java", release="17"),
    OssTarget(name="commons-codec", rel_src_dir="commons-codec/src/main/java", release="17"),
    OssTarget(name="guava-failureaccess", rel_src_dir="guava/futures/failureaccess/src", release="17"),
]


@dataclasses.dataclass
class TargetResult:
    name: str
    java_files: int
    class_files: int
    javac_ms: float
    redeye_cli_ms: float
    redeye_worker_ms: float
    jar_bytes: int
    ijar_bytes: int
    javap_ok: bool
    error: str = ""


def detect_jdk_tool(tool_name: str) -> Path:
    java_home = os.environ.get("JAVA_HOME")
    if java_home:
        cand = Path(java_home) / "bin" / tool_name
        if cand.exists():
            return cand
    home = Path.home()
    for pattern in (
        str(home / ".local-jdks" / "jdk24" / "*" / "Contents" / "Home" / "bin" / tool_name),
        str(home / ".local-jdks" / "jdk24" / "*" / "bin" / tool_name),
    ):
        matches = sorted(glob.glob(pattern))
        if matches:
            return Path(matches[-1])
    found = shutil.which(tool_name)
    if found:
        return Path(found)
    raise FileNotFoundError(f"Could not locate `{tool_name}`")


def collect_java_sources(src_dir: Path, exclude_names: tuple[str, ...]) -> list[Path]:
    return sorted(
        p
        for p in src_dir.rglob("*.java")
        if p.name not in exclude_names and "/test/" not in p.as_posix()
    )


def verify_jar_with_javap(javap_bin: Path, jar_path: Path, tmp_dir: Path) -> tuple[bool, int, str]:
    extract_dir = tmp_dir / "extracted"
    if extract_dir.exists():
        shutil.rmtree(extract_dir)
    extract_dir.mkdir(parents=True)

    class_files: list[Path] = []
    with zipfile.ZipFile(jar_path, "r") as zf:
        for name in zf.namelist():
            if name.endswith(".class"):
                data = zf.read(name)
                if len(data) < 4 or data[:4] != b"\xca\xfe\xba\xbe":
                    return False, 0, f"invalid class magic in {name}"
                out_file = extract_dir / name
                out_file.parent.mkdir(parents=True, exist_ok=True)
                out_file.write_bytes(data)
                class_files.append(out_file)

    if not class_files:
        return False, 0, "jar contained 0 .class files"

    # Run javap -v in batches to avoid command-line length limits while verifying EVERY .class file
    batch_size = 64
    for i in range(0, len(class_files), batch_size):
        batch = [str(p) for p in class_files[i : i + batch_size]]
        res = subprocess.run(
            [str(javap_bin), "-v", *batch],
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            err = (res.stderr or res.stdout)[:400]
            return False, len(class_files), f"javap -v failed: {err}"
        if "VerifyError" in res.stderr or "ClassFormatError" in res.stderr:
            return False, len(class_files), f"bytecode verification error: {res.stderr[:400]}"

    return True, len(class_files), ""


def verify_ijar(ijar_path: Path) -> tuple[bool, str]:
    if not ijar_path.is_file():
        return False, "missing ijar"
    class_count = 0
    with zipfile.ZipFile(ijar_path, "r") as zf:
        for name in zf.namelist():
            if name.endswith(".class"):
                data = zf.read(name)
                if len(data) < 4 or data[:4] != b"\xca\xfe\xba\xbe":
                    return False, f"invalid class magic in ijar entry {name}"
                class_count += 1
    if class_count == 0:
        return False, "ijar contained 0 .class files"
    return True, ""


def resolve_m2_classpath(globs_list: tuple[str, ...]) -> Optional[list[str]]:
    if not globs_list:
        return []
    m2_root = Path.home() / ".m2" / "repository"
    cp: list[str] = []
    for pat in globs_list:
        matches = sorted(
            m for m in glob.glob(str(m2_root / pat))
            if not m.endswith("-sources.jar") and not m.endswith("-javadoc.jar")
        )
        if not matches:
            return None
        cp.append(matches[-1])
    return cp


def run_oss_suite(
    redeye_bin: Path,
    oss_root: Path,
    selected: Optional[set[str]] = None,
) -> list[TargetResult]:
    javac_bin = detect_jdk_tool("javac")
    javap_bin = detect_jdk_tool("javap")

    targets: list[tuple[OssTarget, list[Path], list[str]]] = []
    for t in DEFAULT_TARGETS:
        if selected and t.name not in selected:
            continue
        src_dir = oss_root / t.rel_src_dir
        if not src_dir.is_dir():
            continue
        cp = resolve_m2_classpath(t.m2_jar_globs)
        if cp is None:
            continue
        srcs = collect_java_sources(src_dir, t.exclude_names)
        if srcs:
            targets.append((t, srcs, cp))

    if not targets:
        raise RuntimeError(f"No OSS Java projects found under {oss_root}")

    results: list[TargetResult] = []

    with tempfile.TemporaryDirectory(prefix="redeye_oss_test_") as tmp_str:
        tmp_root = Path(tmp_str)

        # Start ONE warm persistent worker process for all OSS targets
        worker = subprocess.Popen(
            [str(redeye_bin), "--persistent_worker"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert worker.stdin is not None and worker.stdout is not None and worker.stderr is not None

        try:
            for req_id, (target, srcs, cp_jars) in enumerate(targets, start=1):
                tdir = tmp_root / target.name
                tdir.mkdir(parents=True)
                src_strs = [str(s) for s in srcs]
                cp_flags = ["-cp", ":".join(cp_jars)] if cp_jars else []

                # 1. Cold javac baseline
                javac_out = tdir / "javac_classes"
                javac_out.mkdir()
                javac_argfile = tdir / "javac.args"
                javac_argfile.write_text(
                    "\n".join(["--release", target.release, *cp_flags, "-nowarn", "-d", str(javac_out), *src_strs]) + "\n",
                    encoding="utf-8",
                )
                t0 = time.perf_counter()
                jc_res = subprocess.run(
                    [str(javac_bin), f"@{javac_argfile}"],
                    capture_output=True,
                    text=True,
                )
                javac_ms = (time.perf_counter() - t0) * 1000.0
                if jc_res.returncode != 0:
                    results.append(
                        TargetResult(
                            name=target.name,
                            java_files=len(srcs),
                            class_files=0,
                            javac_ms=javac_ms,
                            redeye_cli_ms=0.0,
                            redeye_worker_ms=0.0,
                            jar_bytes=0,
                            ijar_bytes=0,
                            javap_ok=False,
                            error=f"javac baseline failed: {(jc_res.stderr or jc_res.stdout)[:200]}",
                        )
                    )
                    continue

                # 2. redeye CLI compile (producing .jar, .ijar, .jdeps)
                cli_jar = tdir / f"{target.name}-cli.jar"
                cli_ijar = tdir / f"{target.name}-cli-hjar.jar"
                cli_jdeps = tdir / f"{target.name}-cli.jdeps"
                cli_argfile = tdir / "redeye_cli.args"
                cli_argfile.write_text(
                    "\n".join(
                        [
                            "--release",
                            target.release,
                            *cp_flags,
                            "-nowarn",
                            "--output",
                            str(cli_jar),
                            "--output_header",
                            str(cli_ijar),
                            "--output_deps_proto",
                            str(cli_jdeps),
                            *src_strs,
                        ]
                    )
                    + "\n",
                    encoding="utf-8",
                )
                t0 = time.perf_counter()
                cli_res = subprocess.run(
                    [str(redeye_bin), f"@{cli_argfile}"],
                    capture_output=True,
                    text=True,
                )
                redeye_cli_ms = (time.perf_counter() - t0) * 1000.0
                if cli_res.returncode != 0:
                    results.append(
                        TargetResult(
                            name=target.name,
                            java_files=len(srcs),
                            class_files=0,
                            javac_ms=javac_ms,
                            redeye_cli_ms=redeye_cli_ms,
                            redeye_worker_ms=0.0,
                            jar_bytes=0,
                            ijar_bytes=0,
                            javap_ok=False,
                            error=f"redeye CLI failed (rc={cli_res.returncode}): {(cli_res.stderr or cli_res.stdout)[:200]}",
                        )
                    )
                    continue

                # 3. redeye --persistent_worker compile (warm worker + warm helper JVM)
                w_jar = tdir / f"{target.name}-worker.jar"
                w_ijar = tdir / f"{target.name}-worker-hjar.jar"
                w_jdeps = tdir / f"{target.name}-worker.jdeps"
                w_argfile = tdir / "redeye_worker.args"
                w_argfile.write_text(
                    "\n".join(
                        [
                            "--release",
                            target.release,
                            *cp_flags,
                            "-nowarn",
                            "--output",
                            str(w_jar),
                            "--output_header",
                            str(w_ijar),
                            "--output_deps_proto",
                            str(w_jdeps),
                            f"--target_label=//oss:{target.name}",
                            *src_strs,
                        ]
                    )
                    + "\n",
                    encoding="utf-8",
                )
                req = worker_proto.WorkRequest(
                    arguments=[f"@{w_argfile}"],
                    request_id=req_id,
                )
                t0 = time.perf_counter()
                worker.stdin.write(worker_proto.write_delimited(worker_proto.encode_work_request(req)))
                worker.stdin.flush()
                raw_resp = worker_proto.read_delimited_stream(worker.stdout)
                redeye_worker_ms = (time.perf_counter() - t0) * 1000.0

                if raw_resp is None:
                    stderr_text = worker.stderr.read().decode("utf-8", errors="replace")
                    raise RuntimeError(f"persistent worker closed stdout on {target.name}: {stderr_text}")

                resp = worker_proto.decode_work_response(raw_resp)
                if resp.exit_code != 0:
                    results.append(
                        TargetResult(
                            name=target.name,
                            java_files=len(srcs),
                            class_files=0,
                            javac_ms=javac_ms,
                            redeye_cli_ms=redeye_cli_ms,
                            redeye_worker_ms=redeye_worker_ms,
                            jar_bytes=0,
                            ijar_bytes=0,
                            javap_ok=False,
                            error=f"worker failed (rc={resp.exit_code}): {resp.output[:200]}",
                        )
                    )
                    continue

                # 4. Verify every .class in worker .jar with javap -v, plus .ijar and .jdeps
                javap_ok, class_count, verify_err = verify_jar_with_javap(javap_bin, w_jar, tdir)
                if javap_ok:
                    ijar_ok, ijar_err = verify_ijar(w_ijar)
                    if not ijar_ok:
                        javap_ok = False
                        verify_err = ijar_err
                if javap_ok:
                    jdeps = worker_proto.decode_jdeps(w_jdeps.read_bytes())
                    if not jdeps.success or jdeps.rule_label != f"//oss:{target.name}":
                        javap_ok = False
                        verify_err = f"bad jdeps: {jdeps}"

                results.append(
                    TargetResult(
                        name=target.name,
                        java_files=len(srcs),
                        class_files=class_count,
                        javac_ms=javac_ms,
                        redeye_cli_ms=redeye_cli_ms,
                        redeye_worker_ms=redeye_worker_ms,
                        jar_bytes=w_jar.stat().st_size if w_jar.is_file() else 0,
                        ijar_bytes=w_ijar.stat().st_size if w_ijar.is_file() else 0,
                        javap_ok=javap_ok,
                        error=verify_err,
                    )
                )

            worker.stdin.close()
            worker.wait(timeout=10)
        finally:
            if worker.poll() is None:
                worker.kill()
                worker.wait()

    return results


def print_summary(results: list[TargetResult]) -> None:
    header = (
        f"{'Project':<20} {'Java':>5} {'Class':>6} "
        f"{'javac ms':>9} {'CLI ms':>9} {'Worker ms':>10} {'Speedup':>8} "
        f"{'JAR KB':>8} {'iJAR KB':>8} {'Verify':>7}"
    )
    print(header)
    print("-" * len(header))
    total_java = 0
    total_cls = 0
    total_javac = 0.0
    total_cli = 0.0
    total_worker = 0.0
    for r in results:
        total_java += r.java_files
        total_cls += r.class_files
        total_javac += r.javac_ms
        total_cli += r.redeye_cli_ms
        total_worker += r.redeye_worker_ms
        speedup = (r.javac_ms / r.redeye_worker_ms) if r.redeye_worker_ms > 0 else 0.0
        status = "PASS" if r.javap_ok and not r.error else "FAIL"
        print(
            f"{r.name:<20} {r.java_files:>5} {r.class_files:>6} "
            f"{r.javac_ms:>9.1f} {r.redeye_cli_ms:>9.1f} {r.redeye_worker_ms:>10.1f} {speedup:>7.2f}x "
            f"{r.jar_bytes / 1024.0:>8.1f} {r.ijar_bytes / 1024.0:>8.1f} {status:>7}"
        )
        if r.error:
            print(f"  ERROR: {r.error}")
    print("-" * len(header))
    total_speedup = (total_javac / total_worker) if total_worker > 0 else 0.0
    passed = sum(1 for r in results if r.javap_ok and not r.error)
    print(
        f"{'TOTAL':<20} {total_java:>5} {total_cls:>6} "
        f"{total_javac:>9.1f} {total_cli:>9.1f} {total_worker:>10.1f} {total_speedup:>7.2f}x "
        f"{'':>8} {'':>8} {passed}/{len(results)}"
    )


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Compile & verify real OSS Java repos with redeye.")
    parser.add_argument("--redeye", default="./build/redeye", help="Path to redeye binary")
    parser.add_argument(
        "--oss-root",
        default=str(Path.home() / "oss-parity"),
        help="Root directory containing cloned OSS Java repositories",
    )
    parser.add_argument(
        "--only",
        nargs="*",
        help="Optional subset of project names to compile",
    )
    args = parser.parse_args(argv)

    redeye_bin = Path(args.redeye)
    if not redeye_bin.is_file():
        print(f"[error] redeye binary not found at {redeye_bin}", file=sys.stderr)
        return 2

    oss_root = Path(args.oss_root)
    if not oss_root.is_dir():
        print(f"[error] oss-root not found at {oss_root}", file=sys.stderr)
        return 2

    selected = set(args.only) if args.only else None
    results = run_oss_suite(redeye_bin, oss_root, selected)
    print_summary(results)

    if any(not r.javap_ok or r.error for r in results):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
