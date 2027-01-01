"""Pure unit tests for tools/corpus/scale_bench.py (no javac/redeye invocations)."""
from __future__ import annotations

import importlib.util
import pathlib
import sys
import unittest


def _load_scale_bench():
    path = pathlib.Path(__file__).resolve().with_name("scale_bench.py")
    spec = importlib.util.spec_from_file_location("scale_bench", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


sb = _load_scale_bench()


class DetectTimerTests(unittest.TestCase):
    def test_explicit_timer_passthrough(self) -> None:
        for name in ("py", "perf", "gtime"):
            self.assertEqual(sb.detect_timer(name), name)


class GeneratorTests(unittest.TestCase):
    def test_registry_keys_and_monotonic_sizes(self) -> None:
        expected = {
            "nested_generic_calls",
            "diamond_interfaces",
            "deep_conditionals",
            "inheritance_chain",
            "many_overloads",
        }
        self.assertEqual(set(sb.GENERATORS.keys()), expected)
        self.assertEqual(set(sb.DEFAULT_SIZES.keys()), expected)
        self.assertEqual(set(sb.QUICK_SIZES.keys()), expected)
        for table in (sb.DEFAULT_SIZES, sb.QUICK_SIZES):
            for shape, sizes in table.items():
                self.assertGreaterEqual(len(sizes), 2, shape)
                self.assertTrue(all(s > 0 for s in sizes), shape)
                self.assertEqual(sizes, sorted(set(sizes)), shape)

    def test_gen_nested_generic_calls(self) -> None:
        fname0, src0 = sb.gen_nested_generic_calls(0)
        self.assertEqual(fname0, "NestedGenericCalls.java")
        self.assertIn('return "seed";', src0)

        fname4, src4 = sb.gen_nested_generic_calls(4)
        self.assertEqual(fname4, "NestedGenericCalls.java")
        self.assertIn('return id(id(id(id("seed"))));', src4)

    def test_gen_diamond_interfaces(self) -> None:
        fname0, src0 = sb.gen_diamond_interfaces(0)
        self.assertEqual(fname0, "DiamondInterfaces.java")
        self.assertIn("implements A0, B0", src0)
        self.assertIn("f() + a0() + b0()", src0)

        _, src3 = sb.gen_diamond_interfaces(3)
        self.assertIn("interface A3 extends A2, B2", src3)
        self.assertIn("interface B3 extends A2, B2", src3)
        self.assertIn("implements A3, B3", src3)
        self.assertIn("f() + a3() + b3()", src3)

    def test_gen_deep_conditionals(self) -> None:
        fname, src = sb.gen_deep_conditionals(3)
        self.assertEqual(fname, "DeepConditionals.java")
        for m in range(6):
            self.assertIn(f"static int m{m}(int c)", src)
        self.assertEqual(src.count("?"), 6 * 3)

        _, src0 = sb.gen_deep_conditionals(0)
        self.assertIn("return -1;", src0)
        self.assertEqual(src0.count("?"), 0)

    def test_gen_inheritance_chain(self) -> None:
        fname0, src0 = sb.gen_inheritance_chain(0)
        self.assertEqual(fname0, "InheritanceChain.java")
        self.assertIn("C0 x = new C0();", src0)
        self.assertNotIn("extends C", src0)

        _, src3 = sb.gen_inheritance_chain(3)
        self.assertIn("class C3 extends C2", src3)
        self.assertIn("@Override public C3 self()", src3)
        self.assertIn("C3 x = new C3(); return x.self().f0() + x.f3();", src3)

    def test_gen_many_overloads_chunking(self) -> None:
        fname0, src0 = sb.gen_many_overloads(0)
        self.assertEqual(fname0, "ManyOverloads.java")
        self.assertIn("static int run() { return 0; }", src0)
        self.assertNotIn("call0()", src0)

        _, src100 = sb.gen_many_overloads(100)
        self.assertIn("static int call0()", src100)
        self.assertNotIn("static int call1()", src100)
        self.assertIn("static int run() { return call0(); }", src100)

        _, src250 = sb.gen_many_overloads(250)
        self.assertIn("static int call0()", src250)
        self.assertIn("static int call1()", src250)
        self.assertIn("static int call2()", src250)
        self.assertNotIn("static int call3()", src250)
        self.assertIn("static int run() { return call0() + call1() + call2(); }", src250)


class CompareClassesTests(unittest.TestCase):
    def test_empty(self) -> None:
        self.assertEqual(
            sb.compare_classes({}, {}),
            {"status": "DIFF(empty)", "identical": 0, "differing": 0, "missing": 0, "extra": 0},
        )

    def test_exact_match(self) -> None:
        ref = {"A.class": b"\xca\xfe", "p/B.class": b"\xba\xbe"}
        got = {"p/B.class": b"\xba\xbe", "A.class": b"\xca\xfe"}
        self.assertEqual(
            sb.compare_classes(ref, got),
            {"status": "EXACT", "identical": 2, "differing": 0, "missing": 0, "extra": 0},
        )

    def test_diff_miss_extra_combined(self) -> None:
        ref = {
            "Same.class": b"1",
            "Diff.class": b"2",
            "Miss1.class": b"3",
            "Miss2.class": b"4",
        }
        got = {
            "Same.class": b"1",
            "Diff.class": b"X",
            "Extra.class": b"5",
        }
        self.assertEqual(
            sb.compare_classes(ref, got),
            {
                "status": "DIFF(diff=1,miss=2,extra=1)",
                "identical": 1,
                "differing": 1,
                "missing": 2,
                "extra": 1,
            },
        )

    def test_single_mismatch_variants(self) -> None:
        self.assertEqual(sb.compare_classes({"A.class": b"1"}, {"A.class": b"2"})["status"], "DIFF(diff=1)")
        self.assertEqual(sb.compare_classes({"A.class": b"1"}, {})["status"], "DIFF(miss=1)")
        self.assertEqual(sb.compare_classes({}, {"A.class": b"1"})["status"], "DIFF(extra=1)")


class ParseTierTests(unittest.TestCase):
    def test_parse_tier_variants(self) -> None:
        self.assertEqual(sb.parse_tier("[redeye] tier=Hottest\n"), "Hottest")
        self.assertEqual(sb.parse_tier("warn line\n[redeye]\t  tier=Hotish extra=1\n"), "Hotish")
        self.assertEqual(sb.parse_tier("[redeye] tier=Normal\n[redeye] tier=Hottest\n"), "Normal")
        self.assertEqual(sb.parse_tier("[redeye] tier=fallback-0\n"), "fallback-0")
        self.assertEqual(sb.parse_tier(""), "unknown")
        self.assertEqual(sb.parse_tier("[other] tier=Hottest\n"), "unknown")


class FitExponentTests(unittest.TestCase):
    def test_exact_power_laws(self) -> None:
        linear = [(10, 30), (20, 60), (40, 120), (80, 240)]
        self.assertEqual(sb.fit_exponent(linear), {"ols": 1.0, "r2": 1.0, "peak": 1.0, "n_points": 4})

        quad = [(5, 50), (10, 200), (20, 800)]
        self.assertEqual(sb.fit_exponent(quad), {"ols": 2.0, "r2": 1.0, "peak": 2.0, "n_points": 3})

        cubic = [(2, 4), (4, 32), (8, 256)]
        self.assertEqual(sb.fit_exponent(cubic), {"ols": 3.0, "r2": 1.0, "peak": 3.0, "n_points": 3})

    def test_constant_series_has_zero_slope_and_unit_r2(self) -> None:
        res = sb.fit_exponent([(4, 5.0), (8, 5.0), (16, 5.0)])
        self.assertEqual(res, {"ols": 0.0, "r2": 1.0, "peak": 0.0, "n_points": 3})

    def test_unsorted_and_filtered_points(self) -> None:
        pts = [(8, 64), (0, 10), (4, 8), (2, 2), (16, None), (32, -5), (-1, 100)]
        res = sb.fit_exponent(pts)
        # Valid sorted points: (2, 2), (4, 8), (8, 64) -> log2 y = 1, 3, 6 at log2 n = 1, 2, 3.
        self.assertEqual(res["n_points"], 3)
        self.assertAlmostEqual(res["ols"], 2.5, places=3)
        self.assertEqual(res["peak"], 3.0)
        self.assertLess(res["r2"], 1.0)
        self.assertGreater(res["r2"], 0.95)

    def test_insufficient_or_degenerate_x(self) -> None:
        empty = {"ols": None, "r2": None, "peak": None, "n_points": 0}
        self.assertEqual(sb.fit_exponent([]), empty)
        self.assertEqual(sb.fit_exponent([(0, 1), (4, 0), (8, None)]), empty)
        self.assertEqual(sb.fit_exponent([(4, 2.0)]), {"ols": None, "r2": None, "peak": None, "n_points": 1})
        self.assertEqual(
            sb.fit_exponent([(4, 2.0), (4, 4.0)]),
            {"ols": None, "r2": None, "peak": None, "n_points": 2},
        )

    def test_duplicate_top_n_yields_none_peak(self) -> None:
        res = sb.fit_exponent([(2, 2), (4, 4), (4, 4)])
        self.assertEqual(res["ols"], 1.0)
        self.assertEqual(res["r2"], 1.0)
        self.assertIsNone(res["peak"])
        self.assertEqual(res["n_points"], 3)


class MedianRunsTests(unittest.TestCase):
    def test_single_sample_returned(self) -> None:
        s = {"rc": 0, "wall_s": 0.123456, "cpu_s": 0.1, "instructions": 100, "max_rss_kb": 500}
        self.assertEqual(sb.median_runs([s]), s)

    def test_odd_count_and_metadata_from_last(self) -> None:
        s1 = {"rc": 0, "wall_s": 1.0, "cpu_s": 0.9, "instructions": 300, "max_rss_kb": 100, "stderr": "first"}
        s2 = {"rc": 0, "wall_s": 3.0, "cpu_s": 0.5, "instructions": 100, "max_rss_kb": 300, "stderr": "second"}
        s3 = {"rc": 0, "wall_s": 2.0, "cpu_s": 0.7, "instructions": 200, "max_rss_kb": 200, "stderr": "last"}
        orig_last = dict(s3)
        med = sb.median_runs([s1, s2, s3])
        self.assertEqual(med["wall_s"], 2.0)
        self.assertEqual(med["cpu_s"], 0.7)
        self.assertEqual(med["instructions"], 200)
        self.assertEqual(med["max_rss_kb"], 200)
        self.assertEqual(med["stderr"], "last")
        self.assertEqual(s3, orig_last)

    def test_even_count_and_missing_instructions(self) -> None:
        samples = [
            {"rc": 0, "wall_s": 1.0, "cpu_s": 0.1111111, "instructions": None, "max_rss_kb": 10},
            {"rc": 0, "wall_s": 2.0, "cpu_s": 0.2222222, "instructions": 100, "max_rss_kb": 11},
            {"rc": 0, "wall_s": 3.0, "cpu_s": 0.3333333, "instructions": 101, "max_rss_kb": 12},
            {"rc": 0, "wall_s": 4.0, "cpu_s": 0.4444444, "instructions": None, "max_rss_kb": 13},
        ]
        med = sb.median_runs(samples)
        self.assertEqual(med["wall_s"], 2.5)
        self.assertEqual(med["cpu_s"], 0.277778)
        self.assertEqual(med["instructions"], 100)
        self.assertEqual(med["max_rss_kb"], 11)

    def test_all_none_instructions(self) -> None:
        samples = [
            {"rc": 0, "wall_s": 1.0, "cpu_s": 1.0, "instructions": None, "max_rss_kb": 10},
            {"rc": 0, "wall_s": 2.0, "cpu_s": 2.0, "instructions": None, "max_rss_kb": 20},
        ]
        self.assertIsNone(sb.median_runs(samples)["instructions"])


class ParseSizesSpecTests(unittest.TestCase):
    def test_defaults_and_quick_return_copies(self) -> None:
        shapes = ["nested_generic_calls", "many_overloads"]
        d = sb.parse_sizes_spec(None, shapes, quick=False)
        self.assertEqual(d, {s: sb.DEFAULT_SIZES[s] for s in shapes})
        d["nested_generic_calls"].append(999)
        self.assertNotIn(999, sb.DEFAULT_SIZES["nested_generic_calls"])

        q = sb.parse_sizes_spec("", shapes, quick=True)
        self.assertEqual(q, {s: sb.QUICK_SIZES[s] for s in shapes})

    def test_global_list(self) -> None:
        shapes = ["nested_generic_calls", "deep_conditionals"]
        self.assertEqual(
            sb.parse_sizes_spec(" 2 , 4 , 8 , ", shapes, quick=False),
            {"nested_generic_calls": [2, 4, 8], "deep_conditionals": [2, 4, 8]},
        )

    def test_per_shape_override_preserves_unspecified(self) -> None:
        shapes = ["nested_generic_calls", "diamond_interfaces", "many_overloads"]
        parsed = sb.parse_sizes_spec(
            "nested_generic_calls=3,6; ; many_overloads = 10, 20",
            shapes,
            quick=True,
        )
        self.assertEqual(parsed["nested_generic_calls"], [3, 6])
        self.assertEqual(parsed["diamond_interfaces"], sb.QUICK_SIZES["diamond_interfaces"])
        self.assertEqual(parsed["many_overloads"], [10, 20])

    def test_unknown_shape_exits(self) -> None:
        with self.assertRaises(SystemExit):
            sb.parse_sizes_spec("no_such_shape=1,2", ["nested_generic_calls"], quick=False)

    def test_non_integer_raises(self) -> None:
        with self.assertRaises(ValueError):
            sb.parse_sizes_spec("4,abc", ["nested_generic_calls"], quick=False)


class ComputeExponentsTests(unittest.TestCase):
    def _row(
        self,
        shape: str,
        n: int,
        j_ok: bool = True,
        j_cpu: float = 1.0,
        j_wall: float = 1.0,
        j_ins: int | None = 100,
        redeye: dict | None = None,
    ) -> dict:
        return {
            "shape": shape,
            "n": n,
            "src_bytes": 100,
            "javac": {
                "status": "ok" if j_ok else "timeout",
                "cpu_s": j_cpu,
                "wall_s": j_wall,
                "instructions": j_ins,
                "max_rss_kb": 1024,
                "classes": 1,
            },
            "redeye": redeye,
            "bytes": None,
            "cpu_ratio": None,
        }

    def test_javac_only_and_status_filtering(self) -> None:
        results = [
            self._row("nested_generic_calls", 10, j_cpu=1.0, j_wall=2.0, j_ins=100),
            self._row("nested_generic_calls", 20, j_cpu=2.0, j_wall=4.0, j_ins=400),
            self._row("nested_generic_calls", 40, j_ok=False, j_cpu=999.0, j_wall=999.0, j_ins=999),
        ]
        ex = sb.compute_exponents(results, ["nested_generic_calls"], with_redeye=False)
        entry = ex["nested_generic_calls"]
        self.assertEqual(set(entry.keys()), {"javac_cpu", "javac_wall", "javac_instr"})
        self.assertEqual(entry["javac_cpu"]["ols"], 1.0)
        self.assertEqual(entry["javac_wall"]["ols"], 1.0)
        self.assertEqual(entry["javac_instr"]["ols"], 2.0)

    def test_with_redeye_filters_none_and_failures(self) -> None:
        results = [
            self._row(
                "many_overloads",
                10,
                j_cpu=1.0,
                j_wall=1.0,
                j_ins=None,
                redeye={"status": "ok", "cpu_s": 0.5, "wall_s": 0.5, "instructions": 50},
            ),
            self._row(
                "many_overloads",
                20,
                j_cpu=4.0,
                j_wall=2.0,
                j_ins=None,
                redeye={"status": "ok", "cpu_s": 1.0, "wall_s": 1.0, "instructions": 200},
            ),
            self._row(
                "many_overloads",
                40,
                j_cpu=16.0,
                j_wall=4.0,
                j_ins=None,
                redeye={"status": "rc=1", "cpu_s": 100.0, "wall_s": 100.0, "instructions": 1},
            ),
            self._row("many_overloads", 80, j_ok=False, redeye=None),
        ]
        ex = sb.compute_exponents(results, ["many_overloads"], with_redeye=True)["many_overloads"]
        self.assertEqual(ex["javac_cpu"]["ols"], 2.0)
        self.assertIsNone(ex["javac_instr"]["ols"])
        self.assertEqual(ex["redeye_cpu"]["ols"], 1.0)
        self.assertEqual(ex["redeye_wall"]["ols"], 1.0)
        self.assertEqual(ex["redeye_instr"]["ols"], 2.0)


class FormattingTests(unittest.TestCase):
    def test_fmt_num(self) -> None:
        self.assertEqual(sb.fmt_num(None), "-")
        self.assertEqual(sb.fmt_num(1.23456), "1.235")
        self.assertEqual(sb.fmt_num(1.2, 2), "1.20")
        self.assertEqual(sb.fmt_num(0.0, 0), "0")
        self.assertEqual(sb.fmt_num(-0.5, 1), "-0.5")

    def test_fmt_instr(self) -> None:
        self.assertEqual(sb.fmt_instr(None), "-")
        self.assertEqual(sb.fmt_instr(0), "0")
        self.assertEqual(sb.fmt_instr(999), "999")
        self.assertEqual(sb.fmt_instr(1_000), "1.0K")
        self.assertEqual(sb.fmt_instr(1_550), "1.6K")
        self.assertEqual(sb.fmt_instr(1_000_000), "1.0M")
        self.assertEqual(sb.fmt_instr(2_500_000), "2.5M")
        self.assertEqual(sb.fmt_instr(1_000_000_000), "1.00B")
        self.assertEqual(sb.fmt_instr(1_234_567_890), "1.23B")

    def test_render_markdown_javac_only_and_peak_fallback(self) -> None:
        report = {
            "metadata": {"release": 24, "java_version": "24.0.1", "timer": "py", "redeye": None},
            "results": [
                {
                    "shape": "nested_generic_calls",
                    "n": 4,
                    "src_bytes": 120,
                    "javac": {
                        "status": "ok",
                        "classes": 1,
                        "wall_s": 0.5,
                        "cpu_s": 0.4,
                        "instructions": None,
                        "max_rss_kb": 4096,
                    },
                    "redeye": None,
                    "bytes": None,
                    "cpu_ratio": None,
                }
            ],
            "exponents": {
                "nested_generic_calls": {
                    "javac_wall": {"ols": 1.0, "r2": 0.99, "peak": 1.1, "n_points": 2},
                    "javac_cpu": {"ols": 1.2, "r2": 0.98, "peak": 1.35, "n_points": 2},
                    "javac_instr": {"ols": None, "r2": None, "peak": None, "n_points": 0},
                }
            },
        }
        md = sb.render_markdown(report)
        self.assertTrue(md.endswith("\n"))
        self.assertIn("# Redeye Scale Benchmark (release 24, JDK 24.0.1, timer=py)", md)
        self.assertIn("| `nested_generic_calls` | 4 | 120 | 1 | ok | 0.500 | 0.400 | - | 4096 |", md)
        self.assertIn("| `nested_generic_calls` | 1.00 (0.99) | 1.20 (0.98) | - (-) | 1.35 |", md)

    def test_render_markdown_with_redeye_handles_failures_and_peaks(self) -> None:
        report = {
            "metadata": {"release": 24, "java_version": "24", "timer": "perf", "redeye": "/bin/redeye"},
            "results": [
                {
                    "shape": "many_overloads",
                    "n": 100,
                    "src_bytes": 5000,
                    "javac": {
                        "status": "ok",
                        "classes": 101,
                        "wall_s": 0.8,
                        "cpu_s": 0.7,
                        "instructions": 1_500_000,
                        "max_rss_kb": 10000,
                    },
                    "redeye": {
                        "status": "timeout",
                        "tier": "Hottest",
                        "wall_s": 30.0,
                        "cpu_s": 29.0,
                        "instructions": 2_000_000_000,
                        "max_rss_kb": 20000,
                    },
                    "bytes": None,
                    "cpu_ratio": None,
                },
                {
                    "shape": "many_overloads",
                    "n": 50,
                    "src_bytes": 2500,
                    "javac": {
                        "status": "rc=1",
                        "classes": 0,
                        "wall_s": 0.2,
                        "cpu_s": 0.1,
                        "instructions": 500,
                        "max_rss_kb": 1000,
                    },
                    "redeye": {
                        "status": "ok",
                        "tier": "Hotish",
                        "wall_s": 0.3,
                        "cpu_s": 0.25,
                        "instructions": 2_000,
                        "max_rss_kb": 1500,
                    },
                    "bytes": {"status": "EXACT"},
                    "cpu_ratio": 2.5,
                },
            ],
            "exponents": {
                "many_overloads": {
                    "javac_cpu": {"ols": 1.5, "r2": 1.0, "peak": 1.5, "n_points": 2},
                    "javac_instr": {"ols": 1.6, "r2": 0.99, "peak": 1.7, "n_points": 2},
                    "redeye_cpu": {"ols": 1.1, "r2": 0.95, "peak": 1.25, "n_points": 2},
                    "redeye_instr": {"ols": 1.2, "r2": 0.96, "peak": 1.4, "n_points": 2},
                }
            },
        }
        md = sb.render_markdown(report)
        self.assertIn(
            "| `many_overloads` | 100 | 5000 | 101 | 0.800 | 0.700 | 1.5M | timeout | - | - | - | Hottest | - |",
            md,
        )
        self.assertIn(
            "| `many_overloads` | 50 | 2500 | 0 | rc=1 | - | - | 0.300 | 0.250 | 2.0K | 2.50 | Hotish | EXACT |",
            md,
        )
        # Prefers redeye_instr peak (1.40) over redeye_cpu peak (1.25).
        self.assertIn(
            "| `many_overloads` | 1.50 (1.00) | 1.60 (0.99) | 1.10 (0.95) | 1.20 (0.96) | 1.40 |",
            md,
        )

        # When redeye_instr peak is None, falls back to redeye_cpu peak.
        report["exponents"]["many_overloads"]["redeye_instr"] = {
            "ols": None, "r2": None, "peak": None, "n_points": 0,
        }
        md_fallback = sb.render_markdown(report)
        self.assertIn(
            "| `many_overloads` | 1.50 (1.00) | 1.60 (0.99) | 1.10 (0.95) | - (-) | 1.25 |",
            md_fallback,
        )


if __name__ == "__main__":
    unittest.main()
