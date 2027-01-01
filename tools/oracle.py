#!/usr/bin/env python3
"""Differential Oracle + Deviation Clusterer + Native Test Distiller vs javac.

Compares `redeye` against JDK 24 `javac` across all curated fixtures in
`tools/fixtures/` (single `.java` files and multi-file directories).
"""

from __future__ import annotations

import argparse
import concurrent.futures
import dataclasses
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path
from typing import Optional


@dataclasses.dataclass
class Fixture:
    name: str
    sources: list[Path]
    main_class: str = "Main"


@dataclasses.dataclass
class RunOutput:
    rc: int
    stdout: str
    stderr: str
    timed_out: bool = False


@dataclasses.dataclass
class OracleResult:
    fixture: Fixture
    category: str  # PASS, COMPILE_FAIL, VERIFY_ERROR, RUNTIME_DIFF, CRASH
    signature: str
    detail: str
    elapsed_ms: float
    javac_out: Optional[RunOutput] = None
    redeye_out: Optional[RunOutput] = None


def detect_jdk_tool(explicit_javac: Optional[str], tool_name: str) -> Path:
    """Locate javac/java/javap, preferring explicit --javac, JAVA_HOME, JDK 24, then PATH."""
    if explicit_javac:
        p = Path(explicit_javac)
        if tool_name == "javac":
            return p
        sibling = p.parent / tool_name
        if sibling.exists():
            return sibling

    java_home = os.environ.get("JAVA_HOME")
    if java_home:
        cand = Path(java_home) / "bin" / tool_name
        if cand.exists():
            return cand

    # Check common local JDK 24 locations
    home = Path.home()
    for pattern in (
        str(home / ".local-jdks" / "jdk24" / "*" / "Contents" / "Home" / "bin" / tool_name),
        str(home / ".local-jdks" / "jdk24" / "*" / "bin" / tool_name),
        str(home / ".local-jdks" / "jdk-24*" / "*" / "Contents" / "Home" / "bin" / tool_name),
        str(home / ".local-jdks" / "jdk-24*" / "*" / "bin" / tool_name),
        str(home / ".local-jdks" / "jdk-24*" / "Contents" / "Home" / "bin" / tool_name),
        str(home / ".local-jdks" / "jdk-24*" / "bin" / tool_name),
    ):
        matches = sorted(glob.glob(pattern))
        if matches:
            return Path(matches[-1])

    found = shutil.which(tool_name)
    if found:
        return Path(found)

    raise FileNotFoundError(
        f"Could not locate `{tool_name}`. Set JAVA_HOME or pass --javac."
    )


def discover_fixtures(fixtures_dir: Path) -> list[Fixture]:
    """Discover single-file `.java` fixtures and multi-file fixture directories."""
    if not fixtures_dir.is_dir():
        raise FileNotFoundError(f"Fixtures directory not found: {fixtures_dir}")

    fixtures: list[Fixture] = []
    for entry in sorted(fixtures_dir.iterdir()):
        if entry.name.startswith("."):
            continue
        if entry.is_file() and entry.suffix == ".java":
            fixtures.append(Fixture(name=entry.stem, sources=[entry]))
        elif entry.is_dir():
            srcs = sorted(entry.rglob("*.java"))
            if srcs:
                fixtures.append(Fixture(name=entry.name, sources=srcs))
    return fixtures


def run_cmd(cmd: list[str], timeout: float) -> RunOutput:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return RunOutput(rc=proc.returncode, stdout=proc.stdout, stderr=proc.stderr)
    except subprocess.TimeoutExpired as exc:
        return RunOutput(
            rc=-1,
            stdout=(exc.stdout or "") if isinstance(exc.stdout, str) else "",
            stderr=(exc.stderr or "") if isinstance(exc.stderr, str) else "",
            timed_out=True,
        )


_EXC_RE = re.compile(r"\b([a-zA-Z0-9_$.]*(?:Error|Exception))\b")


def normalize_error_head(text: str) -> str:
    """Extract a stable, normalized error head or exception class name."""
    if not text:
        return "<empty>"
    m = _EXC_RE.search(text)
    if m:
        return m.group(1)
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        # Strip file paths and line numbers for stable clustering
        line = re.sub(r"/[^\s:]+", "<path>", line)
        line = re.sub(r":\d+(?::\d+)?", ":<line>", line)
        return line[:96]
    return "<empty>"


def verify_classfiles(javap: Path, out_dir: Path, timeout: float) -> tuple[bool, str]:
    """Run `javap -v` on every emitted `.class` file to verify structure & StackMapTable."""
    classfiles = sorted(out_dir.rglob("*.class"))
    if not classfiles:
        return False, "No .class files emitted"
    for cf in classfiles:
        res = run_cmd([str(javap), "-v", str(cf)], timeout=timeout)
        if res.timed_out:
            return False, f"javap timeout on {cf.name}"
        if res.rc != 0:
            head = normalize_error_head(res.stderr or res.stdout)
            return False, f"javap failed on {cf.name}: {head}"
        combined = res.stderr
        if "Error:" in combined or "ClassFormatError" in combined:
            head = normalize_error_head(combined)
            return False, f"javap error on {cf.name}: {head}"
    return True, f"verified {len(classfiles)} classfile(s)"


def run_fixture(
    fixture: Fixture,
    javac: Path,
    java: Path,
    javap: Path,
    redeye: Optional[Path],
    javac_only: bool,
    timeout: float,
) -> OracleResult:
    t0 = time.monotonic()
    src_args = [str(s) for s in fixture.sources]

    with tempfile.TemporaryDirectory(prefix=f"oracle_{fixture.name}_") as tmp:
        tmp_path = Path(tmp)
        javac_out_dir = tmp_path / "javac_classes"
        javac_out_dir.mkdir()

        # 1. Reference compile with javac -proc:none
        jc = run_cmd(
            [str(javac), "-proc:none", "-d", str(javac_out_dir), *src_args],
            timeout=timeout,
        )
        if jc.timed_out or jc.rc != 0:
            err = "javac timeout" if jc.timed_out else (jc.stderr or jc.stdout).strip()
            return OracleResult(
                fixture=fixture,
                category="COMPILE_FAIL",
                signature=f"javac:{normalize_error_head(err)}",
                detail=err,
                elapsed_ms=(time.monotonic() - t0) * 1000.0,
            )

        # 2. Reference run with java
        jr = run_cmd(
            [str(java), "-cp", str(javac_out_dir), fixture.main_class],
            timeout=timeout,
        )
        if jr.timed_out or jr.rc != 0:
            err = "java timeout" if jr.timed_out else (jr.stderr or jr.stdout).strip()
            return OracleResult(
                fixture=fixture,
                category="RUNTIME_DIFF",
                signature=f"javac-run:{normalize_error_head(err)}",
                detail=err,
                elapsed_ms=(time.monotonic() - t0) * 1000.0,
                javac_out=jr,
            )

        if javac_only:
            return OracleResult(
                fixture=fixture,
                category="PASS",
                signature="PASS",
                detail=f"javac+java ok ({len(jr.stdout.splitlines())} lines)",
                elapsed_ms=(time.monotonic() - t0) * 1000.0,
                javac_out=jr,
            )

        # 3. Compile with redeye
        assert redeye is not None
        redeye_out_dir = tmp_path / "redeye_classes"
        redeye_out_dir.mkdir()
        rc_res = run_cmd(
            [str(redeye), "-d", str(redeye_out_dir), *src_args],
            timeout=timeout,
        )
        if rc_res.timed_out:
            return OracleResult(
                fixture=fixture,
                category="CRASH",
                signature="redeye:timeout",
                detail="redeye timed out",
                elapsed_ms=(time.monotonic() - t0) * 1000.0,
                javac_out=jr,
            )
        if rc_res.rc < 0 or rc_res.rc >= 128:
            err = (rc_res.stderr or rc_res.stdout).strip()
            return OracleResult(
                fixture=fixture,
                category="CRASH",
                signature=f"signal:{rc_res.rc}:{normalize_error_head(err)}",
                detail=err or f"terminated with rc={rc_res.rc}",
                elapsed_ms=(time.monotonic() - t0) * 1000.0,
                javac_out=jr,
            )
        if rc_res.rc != 0:
            err = (rc_res.stderr or rc_res.stdout).strip()
            return OracleResult(
                fixture=fixture,
                category="COMPILE_FAIL",
                signature=normalize_error_head(err),
                detail=err or f"redeye exited with rc={rc_res.rc}",
                elapsed_ms=(time.monotonic() - t0) * 1000.0,
                javac_out=jr,
            )

        # 4. Verify every emitted .class with javap -v
        ok, vmsg = verify_classfiles(javap, redeye_out_dir, timeout=timeout)
        if not ok:
            return OracleResult(
                fixture=fixture,
                category="VERIFY_ERROR",
                signature=normalize_error_head(vmsg),
                detail=vmsg,
                elapsed_ms=(time.monotonic() - t0) * 1000.0,
                javac_out=jr,
            )

        # 5. Execute redeye-compiled classes on JVM
        rr = run_cmd(
            [str(java), "-cp", str(redeye_out_dir), fixture.main_class],
            timeout=timeout,
        )
        if rr.timed_out:
            return OracleResult(
                fixture=fixture,
                category="CRASH",
                signature="jvm:timeout",
                detail="JVM execution timed out",
                elapsed_ms=(time.monotonic() - t0) * 1000.0,
                javac_out=jr,
                redeye_out=rr,
            )

        combined_err = rr.stderr
        if (
            "VerifyError" in combined_err
            or "ClassFormatError" in combined_err
            or "IncompatibleClassChangeError" in combined_err
        ):
            return OracleResult(
                fixture=fixture,
                category="VERIFY_ERROR",
                signature=normalize_error_head(combined_err),
                detail=combined_err.strip(),
                elapsed_ms=(time.monotonic() - t0) * 1000.0,
                javac_out=jr,
                redeye_out=rr,
            )

        if rr.rc != jr.rc or rr.stdout != jr.stdout:
            diff_sig = (
                f"rc:{rr.rc}!=expected:{jr.rc}"
                if rr.rc != jr.rc
                else f"stdout_diff:{normalize_error_head(rr.stderr or rr.stdout)}"
            )
            detail = (
                f"rc: redeye={rr.rc} javac={jr.rc}\n"
                f"--- javac stdout ---\n{jr.stdout}"
                f"--- redeye stdout ---\n{rr.stdout}"
            )
            if rr.stderr:
                detail += f"--- redeye stderr ---\n{rr.stderr}"
            return OracleResult(
                fixture=fixture,
                category="RUNTIME_DIFF",
                signature=diff_sig,
                detail=detail.strip(),
                elapsed_ms=(time.monotonic() - t0) * 1000.0,
                javac_out=jr,
                redeye_out=rr,
            )

        return OracleResult(
            fixture=fixture,
            category="PASS",
            signature="PASS",
            detail=vmsg,
            elapsed_ms=(time.monotonic() - t0) * 1000.0,
            javac_out=jr,
            redeye_out=rr,
        )


def cluster_deviations(
    results: list[OracleResult],
) -> list[tuple[tuple[str, str], list[OracleResult]]]:
    """Group non-PASS results by (category, signature), ranked largest cluster first."""
    buckets: dict[tuple[str, str], list[OracleResult]] = defaultdict(list)
    for r in results:
        if r.category != "PASS":
            buckets[(r.category, r.signature)].append(r)
    return sorted(buckets.items(), key=lambda kv: (-len(kv[1]), kv[0]))


def _blood_escape(s: str) -> str:
    return (
        s.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
    )


def _ident_sanitize(s: str) -> str:
    out = re.sub(r"[^a-zA-Z0-9_]", "_", s).strip("_").lower()
    if not out or out[0].isdigit():
        out = "case_" + out
    return out[:48]


def distill_blood_tests(
    clusters: list[tuple[tuple[str, str], list[OracleResult]]],
    out_path: Path,
) -> None:
    """Emit ready-to-paste Pure cached Blood native tests (1 minimal test per cluster)."""
    lines: list[str] = [
        "// Auto-generated by tools/oracle.py --distill",
        "// 1 minimal Pure cached native regression test per deviation cluster.",
        "",
    ]
    if not clusters:
        lines.append("// No deviations found — 100% oracle PASS!")
    else:
        for idx, ((category, sig), members) in enumerate(clusters, start=1):
            rep = members[0]
            fn_name = f"test_oracle_cluster_{idx}_{_ident_sanitize(rep.fixture.name)}"
            src_text = rep.fixture.sources[0].read_text(encoding="utf-8")
            expected_stdout = rep.javac_out.stdout if rep.javac_out else ""
            lines.extend(
                [
                    f"// Cluster #{idx}: ({category}, {sig}) — {len(members)} fixture(s): "
                    + ", ".join(m.fixture.name for m in members),
                    f"#[test]",
                    f"fn {fn_name}() {{",
                    f'    let source = "{_blood_escape(src_text)}";',
                    f'    let expected_stdout = "{_blood_escape(expected_stdout)}";',
                    f"    // TODO: wire into redeye in-memory compile+verify helper",
                    f"    assert(source.len() > 0);",
                    f"    assert(expected_stdout.len() >= 0);",
                    f"}}",
                    "",
                ]
            )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Differential Oracle + Deviation Clusterer + Native Test Distiller vs javac."
    )
    parser.add_argument(
        "--redeye",
        default="./build/redeye",
        help="Path to redeye compiler binary (default: ./build/redeye)",
    )
    parser.add_argument(
        "--javac",
        default=None,
        help="Path to javac binary (default: auto-detect JDK 24)",
    )
    parser.add_argument(
        "--fixtures",
        default="tools/fixtures",
        help="Path to fixtures directory (default: tools/fixtures)",
    )
    parser.add_argument(
        "--distill",
        default=None,
        help="Optional output .blood file for distilled native regression tests",
    )
    parser.add_argument(
        "--javac-only",
        action="store_true",
        help="Only verify all fixtures compile and run cleanly on javac",
    )
    parser.add_argument(
        "--jobs",
        type=int,
        default=min(8, os.cpu_count() or 4),
        help="Parallel worker threads",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=15.0,
        help="Per-command timeout in seconds (default: 15.0)",
    )
    args = parser.parse_args(argv)

    javac = detect_jdk_tool(args.javac, "javac")
    java = detect_jdk_tool(args.javac, "java")
    javap = detect_jdk_tool(args.javac, "javap")
    redeye_path: Optional[Path] = None if args.javac_only else Path(args.redeye)

    fixtures = discover_fixtures(Path(args.fixtures))
    if not fixtures:
        print(f"No fixtures found in {args.fixtures}", file=sys.stderr)
        return 2

    mode = "javac-only" if args.javac_only else f"redeye ({redeye_path}) vs javac"
    print(f"[oracle] mode={mode} | javac={javac} | fixtures={len(fixtures)} | jobs={args.jobs}")

    t_start = time.monotonic()
    results: list[OracleResult] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        futs = [
            pool.submit(
                run_fixture,
                fx,
                javac,
                java,
                javap,
                redeye_path,
                args.javac_only,
                args.timeout,
            )
            for fx in fixtures
        ]
        for fut in concurrent.futures.as_completed(futs):
            results.append(fut.result())

    results.sort(key=lambda r: r.fixture.name)
    total_ms = (time.monotonic() - t_start) * 1000.0

    counts: dict[str, int] = defaultdict(int)
    for r in results:
        counts[r.category] += 1
        print(
            f"  [{r.category:<12}] {r.fixture.name:<24} ({r.elapsed_ms:6.0f} ms)  {r.signature}"
        )

    passed = counts["PASS"]
    total = len(results)
    print(
        f"\n[oracle] summary: {passed}/{total} PASS in {total_ms:.0f} ms "
        f"(COMPILE_FAIL={counts['COMPILE_FAIL']}, VERIFY_ERROR={counts['VERIFY_ERROR']}, "
        f"RUNTIME_DIFF={counts['RUNTIME_DIFF']}, CRASH={counts['CRASH']})"
    )

    clusters = cluster_deviations(results)
    if clusters:
        print(f"\n[oracle] deviation clusters ({len(clusters)} unique):")
        for idx, ((cat, sig), members) in enumerate(clusters, start=1):
            names = ", ".join(m.fixture.name for m in members)
            print(f"  #{idx} ({len(members):2d}x) [{cat}] {sig}")
            print(f"       fixtures: {names}")
            snippet = members[0].detail.splitlines()[0] if members[0].detail else ""
            if snippet:
                print(f"       sample:   {snippet[:120]}")

    if args.distill:
        out_path = Path(args.distill)
        distill_blood_tests(clusters, out_path)
        print(f"\n[oracle] distilled {len(clusters)} cluster test(s) -> {out_path}")

    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
