#!/usr/bin/env python3
"""Unit tests for tools/corpus/compare_runs.py (pure stdlib, no subprocesses)."""
from __future__ import annotations

import importlib.util
import io
import json
import pathlib
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

HERE = pathlib.Path(__file__).resolve().parent
COMPARE_RUNS_PATH = HERE / "compare_runs.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("compare_runs", COMPARE_RUNS_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


cr = _load_module()


def _repo(
    name: str,
    *,
    rc: int = 0,
    tier: str = "Hottest",
    files: int = 10,
    classes: int = 15,
    files_native: int | None = None,
    files_javac: int | None = None,
    differ: int = 0,
    extra: int = 0,
    diff_classes: list[str] | None = None,
    extra_classes: list[str] | None = None,
    identical: bool | None = None,
    secs: float = 1.5,
    cpu_s: float | None = None,
    why: str = "",
) -> dict:
    is_hottest = tier == "Hottest"
    is_mixed = tier.startswith("Hottest+")
    if files_javac is None:
        if is_mixed and "=" in tier:
            files_javac = int(tier.rsplit("=", 1)[1])
        elif is_hottest:
            files_javac = 0
        else:
            files_javac = files
    if files_native is None:
        files_native = files - files_javac
    if identical is None:
        identical = (differ == 0 and extra == 0)
    row = {
        "repo": name,
        "rc": rc,
        "tier": tier,
        "files": files,
        "classes": classes,
        "secs": secs,
        "differ": differ,
        "extra": extra,
        "diff_classes": diff_classes or [],
        "extra_classes": extra_classes or [],
        "files_native": files_native,
        "files_javac": files_javac,
        "hottest": is_hottest,
        "mixed": is_mixed,
        "normal": (not is_hottest and not is_mixed),
        "identical": identical,
        "why": why,
    }
    if cpu_s is not None:
        row["cpu_s"] = cpu_s
    return row


def _payload(results: list[dict]) -> dict:
    return {
        "summary": {
            "total_repos": len(results),
            "hottest": sum(r["hottest"] for r in results),
            "hottest_identical": sum(r["hottest"] and r["identical"] for r in results),
            "mixed": sum(r["mixed"] for r in results),
            "mixed_identical": sum(r["mixed"] and r["identical"] for r in results),
            "normal": sum(r["normal"] for r in results),
            "files_native": sum(r["files_native"] for r in results),
            "files_javac": sum(r["files_javac"] for r in results),
            "classes_differ": sum(r["differ"] for r in results),
            "classes_extra": sum(r["extra"] for r in results),
            "diff_repos": [r["repo"] for r in results if not r["identical"]],
        },
        "results": results,
    }


class CompareRunsTests(unittest.TestCase):
    def _run_cli(self, base_data, cand_data, extra_args: list[str] | None = None) -> tuple[int, str, str]:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            base_path = root / "baseline.json"
            cand_path = root / "candidate.json"
            base_path.write_text(json.dumps(base_data), encoding="utf-8")
            cand_path.write_text(json.dumps(cand_data), encoding="utf-8")
            out_buf = io.StringIO()
            err_buf = io.StringIO()
            argv = [str(base_path), str(cand_path)] + (extra_args or [])
            with redirect_stdout(out_buf), redirect_stderr(err_buf):
                rc = cr.main(argv)
            return rc, out_buf.getvalue(), err_buf.getvalue()

    def test_identical_runs(self) -> None:
        rows = [_repo("alpha", files=10, secs=1.0), _repo("beta", tier="Hottest+javac=2", files=8, secs=2.5)]
        rc, out, err = self._run_cli(_payload(rows), _payload(rows))
        self.assertEqual(rc, 0)
        self.assertEqual(err, "")
        self.assertIn("# Corpus Comparison: baseline → candidate", out)
        self.assertIn("## Regressions (0)", out)
        self.assertIn("## Improvements (0)", out)
        self.assertIn("Unchanged: 2 repo(s).", out)
        self.assertIn("**Result:** PASS — 0 regressions", out)

    def test_new_differ_regression_and_allow_regress(self) -> None:
        base = _payload([_repo("jetty", files=100, differ=0)])
        cand = _payload([_repo("jetty", files=100, differ=3, diff_classes=["/A.class", "/B.class", "/C.class"])])
        rc, out, _ = self._run_cli(base, cand)
        self.assertEqual(rc, 1)
        self.assertIn("## Regressions (1)", out)
        self.assertIn("`jetty`", out)
        self.assertIn("differ:0->3", out)
        self.assertIn("lost-identical", out)
        self.assertIn("**Result:** FAIL — 1 regression(s)", out)

        rc_allow, out_allow, _ = self._run_cli(base, cand, ["--allow-regress"])
        self.assertEqual(rc_allow, 0)
        self.assertIn("FAIL — 1 regression(s)", out_allow)

    def test_worsened_differ_regression(self) -> None:
        base = _payload([_repo("vavr", differ=1, identical=False)])
        cand = _payload([_repo("vavr", differ=4, identical=False)])
        rc, out, _ = self._run_cli(base, cand)
        self.assertEqual(rc, 1)
        self.assertIn("differ:1->4", out)
        self.assertNotIn("lost-identical", out)

    def test_lost_identical_flag_without_counts(self) -> None:
        base = _payload([_repo("tink", differ=0, extra=0, identical=True)])
        cand = _payload([_repo("tink", differ=0, extra=0, identical=False)])
        rc, out, _ = self._run_cli(base, cand)
        self.assertEqual(rc, 1)
        self.assertIn("lost-identical", out)

    def test_fixed_differ_improvement(self) -> None:
        base = _payload([_repo("protobuf", differ=5, diff_classes=["/Foo.class"])])
        cand = _payload([_repo("protobuf", differ=0)])
        rc, out, _ = self._run_cli(base, cand)
        self.assertEqual(rc, 0)
        self.assertIn("## Regressions (0)", out)
        self.assertIn("## Improvements (1)", out)
        self.assertIn("differ:5->0", out)
        self.assertIn("gained-identical", out)
        self.assertIn("**Result:** PASS — 0 regressions", out)

    def test_native_to_javac_shift_and_tier_flip(self) -> None:
        base = _payload([_repo("streamex", tier="Hottest", files=20, files_native=20, files_javac=0)])
        cand = _payload([_repo("streamex", tier="Hottest+javac=4", files=20, files_native=16, files_javac=4)])
        rc, out, _ = self._run_cli(base, cand)
        self.assertEqual(rc, 0)
        self.assertIn("## Tier Flips & Coverage Shifts (1)", out)
        self.assertIn("tier:Hottest->Mixed", out)
        self.assertIn("native->javac:-4/+4", out)
        self.assertIn("Hottest → Hottest+javac=4", out)
        self.assertIn("16 (-4)", out)
        self.assertIn("4 (+4)", out)

    def test_extra_class_regression(self) -> None:
        base = _payload([_repo("thrift", extra=0)])
        cand = _payload([_repo("thrift", extra=2, extra_classes=["/X$1.class", "/X$2.class"])])
        rc, out, _ = self._run_cli(base, cand)
        self.assertEqual(rc, 1)
        self.assertIn("## Regressions (1)", out)
        self.assertIn("extra:0->2", out)
        self.assertIn("lost-identical", out)

    def test_crash_and_timeout_detection(self) -> None:
        base = _payload([
            _repo("crasher", rc=0),
            _repo("sloth", rc=0),
            _repo("healed", rc=101, differ=2),
        ])
        cand = _payload([
            _repo("crasher", rc=101),
            _repo("sloth", rc=-9),
            _repo("healed", rc=0, differ=0),
        ])
        rc, out, _ = self._run_cli(base, cand)
        self.assertEqual(rc, 1)
        self.assertIn("crash:rc=0->101", out)
        self.assertIn("timeout:rc=0->-9", out)
        self.assertIn("crash-fixed:rc=101->0", out)
        self.assertIn("| Crashes (rc != 0) | 1 | 2 | +1 | +1 |", out)

    def test_added_and_removed_repos(self) -> None:
        base = _payload([
            _repo("common", tier="Hottest", files=10, secs=1.0),
            _repo("old-repo", tier="Normal", files=5, secs=2.0),
        ])
        cand = _payload([
            _repo("common", tier="Hottest", files=10, secs=1.5),
            _repo("new-repo", tier="Hottest+javac=1", files=7, secs=3.0),
        ])
        rc, out, _ = self._run_cli(base, cand)
        self.assertEqual(rc, 0)
        self.assertIn("## Added Repos (1)", out)
        self.assertIn("`new-repo`", out)
        self.assertIn("## Removed / Missing Repos (1)", out)
        self.assertIn("`old-repo`", out)
        # Common-repo delta for files_native must be 0 even though overall delta is +6.
        self.assertIn("| Files native | 10 | 16 | +6 | 0 |", out)
        self.assertIn("| Files javac | 5 | 1 | -4 | 0 |", out)

    def test_markdown_formatting_cpu_delta_and_options(self) -> None:
        base = _payload([
            _repo("pipe|name", files=10, secs=2.0, cpu_s=4.5),
            _repo("same", files=5, secs=1.0, cpu_s=1.25),
        ])
        cand = _payload([
            _repo("pipe|name", files=10, secs=1.2, cpu_s=3.0, tier="Hottest+javac=1"),
            _repo("same", files=5, secs=1.0, cpu_s=1.25),
        ])
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            base_path = root / "b.json"
            cand_path = root / "c.json"
            md_out = root / "out" / "report.md"
            json_out = root / "out" / "diff.json"
            base_path.write_text(json.dumps(base), encoding="utf-8")
            cand_path.write_text(json.dumps(cand), encoding="utf-8")
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = cr.main([
                    str(base_path),
                    str(cand_path),
                    "--base-label", "wave1",
                    "--cand-label", "wave2",
                    "--show-unchanged",
                    "--out", str(md_out),
                    "--json-out", str(json_out),
                ])
            self.assertEqual(rc, 0)
            out = out_buf.getvalue()
            self.assertEqual(md_out.read_text(encoding="utf-8"), out)
            self.assertIn("# Corpus Comparison: wave1 → wave2", out)
            self.assertIn("| CPU time (s) | 5.75 | 4.25 | -1.50 | -1.50 |", out)
            self.assertIn("CPU Δ", out)
            self.assertIn("-1.50s cpu", out)
            self.assertIn("pipe\\|name", out)
            self.assertIn("## Unchanged Repos (1)", out)

            diff_json = json.loads(json_out.read_text(encoding="utf-8"))
            self.assertFalse(diff_json["has_regressions"])
            self.assertEqual(diff_json["base_label"], "wave1")
            self.assertEqual(diff_json["cand_label"], "wave2")
            self.assertEqual(len(diff_json["shifts"]), 1)
            self.assertEqual(diff_json["shifts"][0]["cpu_delta"], -1.5)
            self.assertEqual(diff_json["unchanged_repos"], ["same"])

    def test_only_filter(self) -> None:
        base = _payload([_repo("keep"), _repo("drop", differ=0)])
        cand = _payload([_repo("keep"), _repo("drop", differ=9)])
        rc, out, _ = self._run_cli(base, cand, ["--only", "keep"])
        self.assertEqual(rc, 0)
        self.assertIn("## Regressions (0)", out)
        self.assertNotIn("drop", out)

    def test_bare_list_and_optional_field_inference(self) -> None:
        base = [
            {"repo": "a", "tier": "Hottest", "files": 12},
            {"repo": "b", "tier": "Hottest+javac=3", "files": 10, "cpu_secs": 2.0},
        ]
        cand = [
            {"repo": "a", "tier": "Hottest", "files": 12, "differ": 0, "extra": 0},
            {"repo": "b", "tier": "Hottest+javac=1", "files": 10, "cpu_secs": 1.25},
        ]
        rc, out, _ = self._run_cli(base, cand)
        self.assertEqual(rc, 0)
        self.assertIn("javac->native:+2/-2", out)
        self.assertIn("| CPU time (s) | 2.00 | 1.25 | -0.75 | -0.75 |", out)

    def test_invalid_schema_and_duplicate_repo_exit_2(self) -> None:
        rc, _, err = self._run_cli({"wrong": []}, _payload([]))
        self.assertEqual(rc, 2)
        self.assertIn("results", err)

        dup = _payload([_repo("a"), _repo("a")])
        rc2, _, err2 = self._run_cli(dup, _payload([]))
        self.assertEqual(rc2, 2)
        self.assertIn("duplicate repo", err2)


if __name__ == "__main__":
    unittest.main()
