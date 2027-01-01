#!/usr/bin/env python3
"""Pure-Python contract definitions, evaluators, and unit tests for REMAINING.md §3F.4.

Covers the black-box diagnostic and stream contract:
  - exit codes 0 (success / warnings without -Werror), 1 (compile errors / -Werror),
    and 2 (CLI / usage / option errors)
  - stdout vs stderr routing
  - diagnostic limits (-Xmaxerrs, -Xmaxwarns)
  - version and usage probes (-version, --full-version, zero-arg usage)
  - -Werror promotion
  - -implicit:none and -implicit:class emission behavior
  - diagnostic location ordering determinism

Modes:
  - Default / unittest: runs only pure unit tests (spawns no compiler process).
  - --list: prints all matrix case IDs and descriptions.
  - --candidate <bin> [--reference <bin>]: executes the black-box matrix against
    the given compiler binary (and optionally compares against a reference JDK
    compiler binary) in an isolated temporary directory.
"""

from __future__ import annotations

import argparse
import dataclasses
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Optional


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

VALID_STREAM_EXPECTATIONS = frozenset({"empty", "nonempty", "any"})
VALID_DIAG_KINDS = frozenset({"error", "warning"})


@dataclasses.dataclass(frozen=True)
class ContractCase:
    """Declarative black-box verification case for §3F.4."""

    case_id: str
    category: str
    description: str
    args_template: tuple[str, ...]
    files: tuple[tuple[str, str], ...] = ()
    sp_files: tuple[tuple[str, str], ...] = ()
    expected_rc: int = 0
    stdout_expect: str = "empty"
    stderr_expect: str = "empty"
    expected_present_classes: tuple[str, ...] = ()
    expected_absent_classes: tuple[str, ...] = ()
    max_diag_count: Optional[int] = None
    diag_kind: Optional[str] = None
    check_order: bool = False
    check_determinism: bool = False


@dataclasses.dataclass(frozen=True)
class RunResult:
    """Captured black-box execution output of a single compiler invocation."""

    rc: int
    stdout: str
    stderr: str
    emitted_classes: tuple[str, ...] = ()


# ---------------------------------------------------------------------------
# Fixture sources (minimal, standalone, clean-room Java snippets)
# ---------------------------------------------------------------------------

SRC_CLEAN = """\
public class Clean {
    public static int value() {
        return 42;
    }
}
"""

SRC_SINGLE_ERROR = """\
public class SingleError {
    public static int bad() {
        return "not-an-int";
    }
}
"""

SRC_MULTI_ERROR = """\
public class MultiError {
    int a = "bad1";
    int b = "bad2";
    int c = "bad3";
    int d = "bad4";
}
"""

SRC_SINGLE_WARNING = """\
import java.util.ArrayList;
import java.util.List;

public class SingleWarn {
    public static List<String> make() {
        List raw = new ArrayList();
        return raw;
    }
}
"""

SRC_MULTI_WARNING = """\
import java.util.ArrayList;
import java.util.List;

public class MultiWarn {
    public static List<String> first() {
        List r1 = new ArrayList();
        return r1;
    }

    public static List<Integer> second() {
        List r2 = new ArrayList();
        return r2;
    }

    public static List<Long> third() {
        List r3 = new ArrayList();
        return r3;
    }
}
"""

SRC_IMPLICIT_MAIN = """\
public class Main {
    public static int call() {
        return Helper.answer();
    }
}
"""

SRC_IMPLICIT_HELPER = """\
public class Helper {
    public static int answer() {
        return 7;
    }
}
"""


# ---------------------------------------------------------------------------
# Contract matrix
# ---------------------------------------------------------------------------

def build_matrix() -> tuple[ContractCase, ...]:
    """Return the canonical §3F.4 black-box verification matrix."""
    return (
        ContractCase(
            case_id="exit0_clean",
            category="exit_codes",
            description="Clean source compiles with exit 0 and silent stdout/stderr.",
            args_template=("-d", "{out}", "{src}/Clean.java"),
            files=(("Clean.java", SRC_CLEAN),),
            expected_rc=0,
            stdout_expect="empty",
            stderr_expect="empty",
            expected_present_classes=("Clean.class",),
        ),
        ContractCase(
            case_id="exit1_single_error",
            category="exit_codes",
            description="Type error exits 1 with diagnostic on stderr and empty stdout.",
            args_template=("-d", "{out}", "{src}/SingleError.java"),
            files=(("SingleError.java", SRC_SINGLE_ERROR),),
            expected_rc=1,
            stdout_expect="empty",
            stderr_expect="nonempty",
            expected_absent_classes=("SingleError.class",),
            diag_kind="error",
        ),
        ContractCase(
            case_id="diag_order_multi_error",
            category="diag_order",
            description="Multiple errors emit deterministically in source order on stderr.",
            args_template=("-d", "{out}", "{src}/MultiError.java"),
            files=(("MultiError.java", SRC_MULTI_ERROR),),
            expected_rc=1,
            stdout_expect="empty",
            stderr_expect="nonempty",
            expected_absent_classes=("MultiError.class",),
            diag_kind="error",
            check_order=True,
            check_determinism=True,
        ),
        ContractCase(
            case_id="xmaxerrs_cap_2",
            category="limits",
            description="-Xmaxerrs 2 caps reported error diagnostics at <= 2.",
            args_template=("-d", "{out}", "-Xmaxerrs", "2", "{src}/MultiError.java"),
            files=(("MultiError.java", SRC_MULTI_ERROR),),
            expected_rc=1,
            stdout_expect="empty",
            stderr_expect="nonempty",
            max_diag_count=2,
            diag_kind="error",
            check_order=True,
        ),
        ContractCase(
            case_id="xmaxerrs_cap_1",
            category="limits",
            description="-Xmaxerrs 1 caps reported error diagnostics at <= 1.",
            args_template=("-d", "{out}", "-Xmaxerrs", "1", "{src}/MultiError.java"),
            files=(("MultiError.java", SRC_MULTI_ERROR),),
            expected_rc=1,
            stdout_expect="empty",
            stderr_expect="nonempty",
            max_diag_count=1,
            diag_kind="error",
        ),
        ContractCase(
            case_id="warn_without_werror",
            category="werror",
            description="Warning with -Xlint:unchecked exits 0 and writes to stderr.",
            args_template=("-d", "{out}", "-Xlint:unchecked", "{src}/SingleWarn.java"),
            files=(("SingleWarn.java", SRC_SINGLE_WARNING),),
            expected_rc=0,
            stdout_expect="empty",
            stderr_expect="nonempty",
            expected_present_classes=("SingleWarn.class",),
            diag_kind="warning",
        ),
        ContractCase(
            case_id="werror_clean",
            category="werror",
            description="-Werror with warning-free source exits 0 and stays silent.",
            args_template=("-d", "{out}", "-Werror", "-Xlint:unchecked", "{src}/Clean.java"),
            files=(("Clean.java", SRC_CLEAN),),
            expected_rc=0,
            stdout_expect="empty",
            stderr_expect="empty",
            expected_present_classes=("Clean.class",),
        ),
        ContractCase(
            case_id="werror_promotes_warning",
            category="werror",
            description="-Werror with unchecked warning exits 1 and writes to stderr.",
            args_template=("-d", "{out}", "-Werror", "-Xlint:unchecked", "{src}/SingleWarn.java"),
            files=(("SingleWarn.java", SRC_SINGLE_WARNING),),
            expected_rc=1,
            stdout_expect="empty",
            stderr_expect="nonempty",
            diag_kind="warning",
        ),
        ContractCase(
            case_id="xmaxwarns_cap_1",
            category="limits",
            description="-Xmaxwarns 1 caps reported warning diagnostics at <= 1.",
            args_template=(
                "-d",
                "{out}",
                "-Xlint:unchecked",
                "-Xmaxwarns",
                "1",
                "{src}/MultiWarn.java",
            ),
            files=(("MultiWarn.java", SRC_MULTI_WARNING),),
            expected_rc=0,
            stdout_expect="empty",
            stderr_expect="nonempty",
            expected_present_classes=("MultiWarn.class",),
            max_diag_count=1,
            diag_kind="warning",
        ),
        ContractCase(
            case_id="xmaxwarns_cap_1_werror",
            category="limits",
            description="-Xmaxwarns 1 combined with -Werror exits 1 and caps warnings at <= 1.",
            args_template=(
                "-d",
                "{out}",
                "-Xlint:unchecked",
                "-Xmaxwarns",
                "1",
                "-Werror",
                "{src}/MultiWarn.java",
            ),
            files=(("MultiWarn.java", SRC_MULTI_WARNING),),
            expected_rc=1,
            stdout_expect="empty",
            stderr_expect="nonempty",
            max_diag_count=1,
            diag_kind="warning",
        ),
        ContractCase(
            case_id="exit2_zero_arg_usage",
            category="cli_usage",
            description="Zero-arg invocation exits 2 and writes usage text to stderr.",
            args_template=(),
            expected_rc=2,
            stdout_expect="empty",
            stderr_expect="nonempty",
        ),
        ContractCase(
            case_id="exit2_no_sources",
            category="cli_usage",
            description="Options without any source file exit 2 and write to stderr.",
            args_template=("-d", "{out}"),
            expected_rc=2,
            stdout_expect="empty",
            stderr_expect="nonempty",
        ),
        ContractCase(
            case_id="exit2_unknown_flag",
            category="cli_usage",
            description="Unknown flag exits 2 and reports error on stderr.",
            args_template=("--no-such-redeye-test-flag",),
            expected_rc=2,
            stdout_expect="empty",
            stderr_expect="nonempty",
        ),
        ContractCase(
            case_id="exit2_missing_opt_value",
            category="cli_usage",
            description="Option missing its required value (-d) exits 2 with stderr message.",
            args_template=("-d",),
            expected_rc=2,
            stdout_expect="empty",
            stderr_expect="nonempty",
        ),
        ContractCase(
            case_id="version_short_stderr",
            category="version",
            description="-version exits 0 and writes version line to stderr (stdout empty).",
            args_template=("-version",),
            expected_rc=0,
            stdout_expect="empty",
            stderr_expect="nonempty",
        ),
        ContractCase(
            case_id="full_version_stdout",
            category="version",
            description="--full-version exits 0 and writes full version line to stdout (stderr empty).",
            args_template=("--full-version",),
            expected_rc=0,
            stdout_expect="nonempty",
            stderr_expect="empty",
        ),
        ContractCase(
            case_id="implicit_none",
            category="implicit",
            description="-implicit:none suppresses class emission for sourcepath-loaded Helper.java.",
            args_template=(
                "-d",
                "{out}",
                "-sourcepath",
                "{sp}",
                "-implicit:none",
                "{src}/Main.java",
            ),
            files=(("Main.java", SRC_IMPLICIT_MAIN),),
            sp_files=(("Helper.java", SRC_IMPLICIT_HELPER),),
            expected_rc=0,
            stdout_expect="empty",
            stderr_expect="empty",
            expected_present_classes=("Main.class",),
            expected_absent_classes=("Helper.class",),
        ),
        ContractCase(
            case_id="implicit_class",
            category="implicit",
            description="-implicit:class emits class files for sourcepath-loaded Helper.java.",
            args_template=(
                "-d",
                "{out}",
                "-sourcepath",
                "{sp}",
                "-implicit:class",
                "{src}/Main.java",
            ),
            files=(("Main.java", SRC_IMPLICIT_MAIN),),
            sp_files=(("Helper.java", SRC_IMPLICIT_HELPER),),
            expected_rc=0,
            stdout_expect="empty",
            stderr_expect="empty",
            expected_present_classes=("Main.class", "Helper.class"),
        ),
    )


# ---------------------------------------------------------------------------
# Pure diagnostic parsing and contract evaluation helpers
# ---------------------------------------------------------------------------

_DIAG_HEADER_RE = re.compile(
    r"^(?P<path>.+?\.java):(?P<line>\d+):\s*(?P<kind>error|warning|note):\s*(?P<msg>.*)$"
)


def extract_diag_headers(stderr_text: str) -> list[tuple[str, int, str]]:
    """Extract (basename, line_no, kind) tuples for diagnostic header lines."""
    headers: list[tuple[str, int, str]] = []
    for raw_line in stderr_text.splitlines():
        m = _DIAG_HEADER_RE.match(raw_line.strip())
        if m:
            basename = os.path.basename(m.group("path"))
            headers.append((basename, int(m.group("line")), m.group("kind")))
    return headers


def extract_diag_locations(stderr_text: str, kind: Optional[str] = None) -> list[tuple[str, int]]:
    """Extract (basename, line_no) pairs, optionally filtered by diagnostic kind."""
    out: list[tuple[str, int]] = []
    for basename, line_no, found_kind in extract_diag_headers(stderr_text):
        if kind is None or found_kind == kind:
            out.append((basename, line_no))
    return out


def count_diagnostics(stderr_text: str, kind: str) -> int:
    """Count emitted diagnostic headers of the requested kind ('error' or 'warning').

    Summary lines (e.g. '2 errors', '1 warning') do not match the header regex
    and are therefore excluded from the count.
    """
    return sum(1 for _, _, found_kind in extract_diag_headers(stderr_text) if found_kind == kind)


def normalize_paths(text: str, replacements: dict[str, str]) -> str:
    """Replace concrete temporary directory paths with stable placeholders."""
    out = text
    for raw, placeholder in sorted(replacements.items(), key=lambda kv: len(kv[0]), reverse=True):
        if raw:
            out = out.replace(raw, placeholder)
    return out


def _check_stream(name: str, expect: str, text: str) -> Optional[str]:
    has_output = len(text.strip()) > 0
    if expect == "empty" and has_output:
        return f"expected {name} to be empty, got {len(text)} chars"
    if expect == "nonempty" and not has_output:
        return f"expected {name} to be non-empty, got empty"
    return None


def evaluate_result(case: ContractCase, result: RunResult) -> list[str]:
    """Validate a single RunResult against a ContractCase's self-contained rules."""
    violations: list[str] = []
    if result.rc != case.expected_rc:
        violations.append(f"exit code {result.rc} != expected {case.expected_rc}")

    for stream_name, expect, content in (
        ("stdout", case.stdout_expect, result.stdout),
        ("stderr", case.stderr_expect, result.stderr),
    ):
        err = _check_stream(stream_name, expect, content)
        if err is not None:
            violations.append(err)

    emitted = set(result.emitted_classes)
    for cls in case.expected_present_classes:
        if cls not in emitted:
            violations.append(f"missing expected class: {cls}")
    for cls in case.expected_absent_classes:
        if cls in emitted:
            violations.append(f"unexpected emitted class: {cls}")

    if case.max_diag_count is not None and case.diag_kind is not None:
        count = count_diagnostics(result.stderr, case.diag_kind)
        if count > case.max_diag_count:
            violations.append(
                f"{case.diag_kind} count {count} exceeds limit {case.max_diag_count}"
            )

    if case.check_order and case.diag_kind is not None:
        locs = extract_diag_locations(result.stderr, case.diag_kind)
        if locs != sorted(locs):
            violations.append(f"{case.diag_kind} diagnostics out of source order: {locs}")

    return violations


def compare_results(
    case: ContractCase,
    candidate: RunResult,
    reference: RunResult,
) -> list[str]:
    """Compare candidate vs reference RunResult for black-box parity."""
    mismatches: list[str] = []
    if candidate.rc != reference.rc:
        mismatches.append(f"exit code candidate={candidate.rc} reference={reference.rc}")

    if bool(candidate.stdout.strip()) != bool(reference.stdout.strip()):
        mismatches.append(
            f"stdout presence mismatch: candidate={bool(candidate.stdout.strip())} "
            f"reference={bool(reference.stdout.strip())}"
        )
    if bool(candidate.stderr.strip()) != bool(reference.stderr.strip()):
        mismatches.append(
            f"stderr presence mismatch: candidate={bool(candidate.stderr.strip())} "
            f"reference={bool(reference.stderr.strip())}"
        )

    if set(candidate.emitted_classes) != set(reference.emitted_classes):
        mismatches.append(
            f"emitted classes mismatch: candidate={sorted(candidate.emitted_classes)} "
            f"reference={sorted(reference.emitted_classes)}"
        )

    if case.diag_kind is not None:
        cand_count = count_diagnostics(candidate.stderr, case.diag_kind)
        ref_count = count_diagnostics(reference.stderr, case.diag_kind)
        if cand_count != ref_count:
            mismatches.append(
                f"{case.diag_kind} count mismatch: candidate={cand_count} reference={ref_count}"
            )
        if case.check_order:
            cand_locs = extract_diag_locations(candidate.stderr, case.diag_kind)
            ref_locs = extract_diag_locations(reference.stderr, case.diag_kind)
            if cand_locs != ref_locs:
                mismatches.append(
                    f"{case.diag_kind} location order mismatch: "
                    f"candidate={cand_locs} reference={ref_locs}"
                )

    return mismatches


# ---------------------------------------------------------------------------
# Filesystem materialization and subprocess runner (used only in CLI mode)
# ---------------------------------------------------------------------------

def materialize_case(case: ContractCase, workdir: Path) -> tuple[list[str], Path]:
    """Write a case's fixture files under workdir and expand argv placeholders."""
    src_dir = workdir / "src"
    sp_dir = workdir / "sp"
    out_dir = workdir / "out"
    src_dir.mkdir(parents=True, exist_ok=True)
    sp_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    for rel, content in case.files:
        target = src_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    for rel, content in case.sp_files:
        target = sp_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    mapping = {
        "{src}": str(src_dir),
        "{sp}": str(sp_dir),
        "{out}": str(out_dir),
    }
    args: list[str] = []
    for token in case.args_template:
        expanded = token
        for key, val in mapping.items():
            expanded = expanded.replace(key, val)
        args.append(expanded)
    return args, out_dir


def list_emitted_classes(out_dir: Path) -> tuple[str, ...]:
    """Return sorted relative POSIX paths of all .class files under out_dir."""
    if not out_dir.exists():
        return ()
    return tuple(
        sorted(p.relative_to(out_dir).as_posix() for p in out_dir.rglob("*.class"))
    )


def run_compiler(binary: str, args: list[str], out_dir: Path, timeout: int = 30) -> RunResult:
    """Execute a compiler binary without a shell and capture outputs."""
    proc = subprocess.run(
        [binary, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )
    return RunResult(
        rc=proc.returncode,
        stdout=proc.stdout,
        stderr=proc.stderr,
        emitted_classes=list_emitted_classes(out_dir),
    )


def _with_release(args: list[str], release: Optional[str]) -> list[str]:
    if not release or not args:
        return args
    if args[0] in {"-version", "--full-version"}:
        return args
    if len(args) == 1 and args[0].startswith("-"):
        return args
    return ["--release", release, *args]


# ---------------------------------------------------------------------------
# Pure unit tests (never invoke any external compiler binary)
# ---------------------------------------------------------------------------

class TestContractMatrixDefinitions(unittest.TestCase):
    def test_unique_ids_and_valid_fields(self) -> None:
        matrix = build_matrix()
        self.assertGreaterEqual(len(matrix), 15)
        ids = [c.case_id for c in matrix]
        self.assertEqual(len(ids), len(set(ids)), "duplicate case_id in matrix")
        for case in matrix:
            self.assertIn(case.stdout_expect, VALID_STREAM_EXPECTATIONS)
            self.assertIn(case.stderr_expect, VALID_STREAM_EXPECTATIONS)
            self.assertIn(case.expected_rc, {0, 1, 2})
            if case.diag_kind is not None:
                self.assertIn(case.diag_kind, VALID_DIAG_KINDS)
            overlap = set(case.expected_present_classes) & set(case.expected_absent_classes)
            self.assertEqual(overlap, set(), f"overlapping class expectations in {case.case_id}")

    def test_covers_required_3f4_dimensions(self) -> None:
        matrix = build_matrix()
        ids = {c.case_id for c in matrix}
        exit_codes = {c.expected_rc for c in matrix}
        self.assertEqual(exit_codes, {0, 1, 2})
        required_ids = {
            "exit0_clean",
            "exit1_single_error",
            "diag_order_multi_error",
            "xmaxerrs_cap_2",
            "xmaxerrs_cap_1",
            "warn_without_werror",
            "werror_clean",
            "werror_promotes_warning",
            "xmaxwarns_cap_1",
            "xmaxwarns_cap_1_werror",
            "exit2_zero_arg_usage",
            "exit2_no_sources",
            "exit2_unknown_flag",
            "exit2_missing_opt_value",
            "version_short_stderr",
            "full_version_stdout",
            "implicit_none",
            "implicit_class",
        }
        self.assertTrue(required_ids.issubset(ids))


class TestDiagnosticParsers(unittest.TestCase):
    def test_count_and_extract_excludes_summary_lines(self) -> None:
        sample = "\n".join([
            "/tmp/abc/src/MultiError.java:2: error: incompatible types: String cannot be converted to int",
            "    int a = \"bad1\";",
            "            ^",
            "/tmp/abc/src/MultiError.java:3: error: incompatible types: String cannot be converted to int",
            "    int b = \"bad2\";",
            "            ^",
            "/tmp/abc/src/MultiError.java:4: warning: unchecked assignment",
            "2 errors",
            "1 warning",
        ])
        self.assertEqual(count_diagnostics(sample, "error"), 2)
        self.assertEqual(count_diagnostics(sample, "warning"), 1)
        self.assertEqual(
            extract_diag_locations(sample, "error"),
            [("MultiError.java", 2), ("MultiError.java", 3)],
        )
        self.assertEqual(
            extract_diag_locations(sample, "warning"),
            [("MultiError.java", 4)],
        )

    def test_normalize_paths_prefers_longest_prefix(self) -> None:
        text = "/tmp/run1/src/A.java:1: error: boom (out=/tmp/run1/out, root=/tmp/run1)"
        norm = normalize_paths(
            text,
            {
                "/tmp/run1": "<ROOT>",
                "/tmp/run1/src": "<SRC>",
                "/tmp/run1/out": "<OUT>",
            },
        )
        self.assertEqual(norm, "<SRC>/A.java:1: error: boom (out=<OUT>, root=<ROOT>)")


class TestContractEvaluation(unittest.TestCase):
    def test_evaluate_clean_and_error_cases(self) -> None:
        by_id = {c.case_id: c for c in build_matrix()}
        clean_ok = RunResult(rc=0, stdout="", stderr="", emitted_classes=("Clean.class",))
        self.assertEqual(evaluate_result(by_id["exit0_clean"], clean_ok), [])

        clean_bad_stream = RunResult(
            rc=0,
            stdout="noise",
            stderr="",
            emitted_classes=("Clean.class",),
        )
        self.assertTrue(evaluate_result(by_id["exit0_clean"], clean_bad_stream))

        err_ok = RunResult(
            rc=1,
            stdout="",
            stderr="/t/SingleError.java:3: error: bad return\n1 error\n",
            emitted_classes=(),
        )
        self.assertEqual(evaluate_result(by_id["exit1_single_error"], err_ok), [])

    def test_evaluate_maxerrs_cap_and_order(self) -> None:
        by_id = {c.case_id: c for c in build_matrix()}
        case = by_id["xmaxerrs_cap_2"]
        ok = RunResult(
            rc=1,
            stdout="",
            stderr="/t/MultiError.java:2: error: a\n/t/MultiError.java:3: error: b\n",
        )
        self.assertEqual(evaluate_result(case, ok), [])

        too_many = RunResult(
            rc=1,
            stdout="",
            stderr=(
                "/t/MultiError.java:2: error: a\n"
                "/t/MultiError.java:3: error: b\n"
                "/t/MultiError.java:4: error: c\n"
            ),
        )
        violations = evaluate_result(case, too_many)
        self.assertTrue(any("exceeds limit 2" in v for v in violations))

        out_of_order = RunResult(
            rc=1,
            stdout="",
            stderr="/t/MultiError.java:4: error: c\n/t/MultiError.java:2: error: a\n",
        )
        order_violations = evaluate_result(case, out_of_order)
        self.assertTrue(any("out of source order" in v for v in order_violations))

    def test_evaluate_implicit_modes(self) -> None:
        by_id = {c.case_id: c for c in build_matrix()}
        none_ok = RunResult(rc=0, stdout="", stderr="", emitted_classes=("Main.class",))
        self.assertEqual(evaluate_result(by_id["implicit_none"], none_ok), [])

        none_bad = RunResult(
            rc=0,
            stdout="",
            stderr="",
            emitted_classes=("Helper.class", "Main.class"),
        )
        self.assertTrue(
            any("unexpected emitted class: Helper.class" in v for v in evaluate_result(by_id["implicit_none"], none_bad))
        )

        cls_ok = RunResult(
            rc=0,
            stdout="",
            stderr="",
            emitted_classes=("Helper.class", "Main.class"),
        )
        self.assertEqual(evaluate_result(by_id["implicit_class"], cls_ok), [])

    def test_compare_results_detects_exit_stream_and_order_drift(self) -> None:
        by_id = {c.case_id: c for c in build_matrix()}
        ver_case = by_id["version_short_stderr"]
        ref_ver = RunResult(rc=0, stdout="", stderr="compiler 24.0.2\n")
        cand_ver_wrong_stream = RunResult(rc=0, stdout="redeye 0.1.0\n", stderr="")
        mismatches = compare_results(ver_case, cand_ver_wrong_stream, ref_ver)
        self.assertEqual(len(mismatches), 2)

        order_case = by_id["diag_order_multi_error"]
        ref_err = RunResult(
            rc=1,
            stdout="",
            stderr="/r/MultiError.java:2: error: x\n/r/MultiError.java:3: error: y\n",
        )
        cand_err_same = RunResult(
            rc=1,
            stdout="",
            stderr="/c/MultiError.java:2: error: x\n/c/MultiError.java:3: error: y\n",
        )
        self.assertEqual(compare_results(order_case, cand_err_same, ref_err), [])

        cand_err_swapped = RunResult(
            rc=1,
            stdout="",
            stderr="/c/MultiError.java:3: error: y\n/c/MultiError.java:2: error: x\n",
        )
        swap_mismatches = compare_results(order_case, cand_err_swapped, ref_err)
        self.assertTrue(any("order mismatch" in m for m in swap_mismatches))


# ---------------------------------------------------------------------------
# CLI runner
# ---------------------------------------------------------------------------

def _run_matrix_cli(args: argparse.Namespace) -> int:
    matrix = build_matrix()
    if args.only:
        matrix = tuple(c for c in matrix if args.only in c.case_id or args.only in c.category)
        if not matrix:
            print(f"No cases matched --only {args.only!r}", file=sys.stderr)
            return 2

    if args.list:
        for case in matrix:
            print(f"{case.case_id:24s} [{case.category}] rc={case.expected_rc} {case.description}")
        return 0

    candidate = args.candidate or os.environ.get("REDEYE_BIN")
    reference = args.reference or os.environ.get("REF_COMPILER")
    if not candidate and not reference:
        suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
        res = unittest.TextTestRunner(verbosity=2).run(suite)
        return 0 if res.wasSuccessful() else 1

    failures = 0
    for case in matrix:
        with tempfile.TemporaryDirectory(prefix=f"redeye-3f4-{case.case_id}-") as tmp:
            tmp_path = Path(tmp)
            cand_res: Optional[RunResult] = None
            ref_res: Optional[RunResult] = None
            problems: list[str] = []

            if candidate:
                c_dir = tmp_path / "cand"
                c_args, c_out = materialize_case(case, c_dir)
                c_args = _with_release(c_args, args.release)
                cand_res = run_compiler(candidate, c_args, c_out, timeout=args.timeout)
                problems.extend(f"cand: {v}" for v in evaluate_result(case, cand_res))
                if case.check_determinism:
                    c_dir2 = tmp_path / "cand2"
                    c_args2, c_out2 = materialize_case(case, c_dir2)
                    c_args2 = _with_release(c_args2, args.release)
                    cand_res2 = run_compiler(candidate, c_args2, c_out2, timeout=args.timeout)
                    if extract_diag_locations(cand_res.stderr) != extract_diag_locations(cand_res2.stderr):
                        problems.append("cand: non-deterministic diagnostic order across repeated runs")

            if reference:
                r_dir = tmp_path / "ref"
                r_args, r_out = materialize_case(case, r_dir)
                r_args = _with_release(r_args, args.release)
                ref_res = run_compiler(reference, r_args, r_out, timeout=args.timeout)
                problems.extend(f"ref: {v}" for v in evaluate_result(case, ref_res))

            if cand_res is not None and ref_res is not None:
                problems.extend(f"diff: {m}" for m in compare_results(case, cand_res, ref_res))

            status = "PASS" if not problems else "FAIL"
            print(f"{status:4s} {case.case_id}")
            for p in problems:
                print(f"     - {p}")
            if problems:
                failures += 1

    total = len(matrix)
    print(f"\nSummary: {total - failures}/{total} passed, {failures} failed")
    return 0 if failures == 0 else 1


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="REMAINING.md §3F.4 diagnostic and stream contract matrix."
    )
    parser.add_argument("--candidate", help="Path to candidate compiler binary (e.g. build/redeye)")
    parser.add_argument("--reference", help="Path to reference JDK compiler binary")
    parser.add_argument("--release", help="Optional --release value (e.g. 17, 21, 24, 25)")
    parser.add_argument("--only", help="Run only cases whose id or category contains this substring")
    parser.add_argument("--timeout", type=int, default=30, help="Per-invocation timeout in seconds")
    parser.add_argument("--list", action="store_true", help="List matrix cases and exit")
    parser.add_argument("--self-test", action="store_true", help="Run pure unit tests only")
    args = parser.parse_args(argv)

    if args.self_test:
        suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
        res = unittest.TextTestRunner(verbosity=2).run(suite)
        return 0 if res.wasSuccessful() else 1

    return _run_matrix_cli(args)


if __name__ == "__main__":
    raise SystemExit(main())
