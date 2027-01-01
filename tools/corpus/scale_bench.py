#!/usr/bin/env python3
"""Synthetic scaling benchmark for redeye vs javac 24 (REMAINING.md section 3E.3).

Generates Java stress cases at growing sizes N across five shapes known to go
superlinear in compilers:
  - nested_generic_calls  nested generic identity calls id(id(...id(x)...))
  - diamond_interfaces    layered diamond interface DAG with default methods
  - deep_conditionals     right-nested ternary conditional chains
  - inheritance_chain     long single-inheritance chain with covariant overrides
  - many_overloads        many sibling-typed overloads and call sites

Compares CPU time, wall time, hardware instructions (when perf is available),
and .class byte equality against javac, then reports OLS and peak log-log
scaling exponents as Markdown and/or JSON.
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import pathlib
import platform
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from typing import Callable


def detect_java_home() -> pathlib.Path:
    env = os.environ.get("JAVA_HOME")
    if env and (pathlib.Path(env) / "bin" / "javac").exists():
        return pathlib.Path(env)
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
            rel = p / "release"
            if not rel.is_file() or not (p / "bin" / "javac").exists():
                continue
            ver, _ = detect_java_version(p)
            if ver:
                if ver == 24:
                    return p
                found.append((ver, p))
    if found:
        found.sort(key=lambda x: x[0], reverse=True)
        return found[0][1]
    javac = shutil.which("javac")
    if javac:
        return pathlib.Path(javac).resolve().parent.parent
    sys.exit("scale_bench.py: could not locate JDK (set JAVA_HOME)")


def detect_java_version(java_home: pathlib.Path) -> tuple[int, str]:
    rel = java_home / "release"
    if rel.is_file():
        text = rel.read_text(errors="replace")
        m = re.search(r'^JAVA_VERSION="([^"]+)"', text, re.M)
        if m:
            ver_str = m.group(1)
            parts = re.findall(r"\d+", ver_str)
            if parts:
                major = int(parts[1]) if parts[0] == "1" and len(parts) > 1 else int(parts[0])
                return major, ver_str
    return 0, "unknown"


def detect_timer(requested: str) -> str:
    if requested != "auto":
        return requested
    if shutil.which("perf"):
        try:
            r = subprocess.run(
                ["perf", "stat", "-e", "instructions", "--", "true"],
                capture_output=True, timeout=5,
            )
            if r.returncode == 0:
                return "perf"
        except (OSError, subprocess.SubprocessError):
            pass
    gtime = pathlib.Path("/usr/bin/time")
    if gtime.is_file():
        try:
            r = subprocess.run([str(gtime), "--version"], capture_output=True, text=True, timeout=5)
            if "gnu" in (r.stdout + r.stderr).lower():
                return "gtime"
        except (OSError, subprocess.SubprocessError):
            pass
    return "py"


# ---------------------------------------------------------------------------
# Synthetic Java stress generators
# ---------------------------------------------------------------------------

def gen_nested_generic_calls(n: int) -> tuple[str, str]:
    expr = '"seed"'
    for _ in range(n):
        expr = f"id({expr})"
    src = (
        "class NestedGenericCalls {\n"
        "    static <T> T id(T x) { return x; }\n"
        "    static String run() {\n"
        f"        return {expr};\n"
        "    }\n"
        "}\n"
    )
    return "NestedGenericCalls.java", src


def gen_diamond_interfaces(n: int) -> tuple[str, str]:
    lines = [
        "interface Base { int f(); }",
        "interface A0 extends Base { default int a0() { return 0; } }",
        "interface B0 extends Base { default int b0() { return 0; } }",
    ]
    for k in range(1, n + 1):
        lines.append(
            f"interface A{k} extends A{k - 1}, B{k - 1} {{ default int a{k}() {{ return {k}; }} }}"
        )
        lines.append(
            f"interface B{k} extends A{k - 1}, B{k - 1} {{ default int b{k}() {{ return {k}; }} }}"
        )
    lines.append(
        f"class DiamondInterfaces implements A{n}, B{n} {{\n"
        "    @Override public int f() { return 0; }\n"
        f"    int sum() {{ return f() + a{n}() + b{n}(); }}\n"
        "}"
    )
    return "DiamondInterfaces.java", "\n".join(lines) + "\n"


def gen_deep_conditionals(n: int) -> tuple[str, str]:
    methods = []
    # Multiple methods amplify attribution cost without risking giant single-method bytecode.
    for m in range(6):
        expr = "-1"
        for k in range(n - 1, -1, -1):
            expr = f"(c == {k} ? {k + m} : ({expr}))"
        methods.append(f"    static int m{m}(int c) {{ return {expr}; }}")
    src = "class DeepConditionals {\n" + "\n".join(methods) + "\n}\n"
    return "DeepConditionals.java", src


def gen_inheritance_chain(n: int) -> tuple[str, str]:
    lines = [
        "class C0 {\n"
        "    public C0 self() { return this; }\n"
        "    public int f0() { return 0; }\n"
        "}"
    ]
    for k in range(1, n + 1):
        lines.append(
            f"class C{k} extends C{k - 1} {{\n"
            f"    @Override public C{k} self() {{ return this; }}\n"
            f"    public int f{k}() {{ return {k}; }}\n"
            "}"
        )
    lines.append(
        "class InheritanceChain {\n"
        f"    static int run() {{ C{n} x = new C{n}(); return x.self().f0() + x.f{n}(); }}\n"
        "}"
    )
    return "InheritanceChain.java", "\n".join(lines) + "\n"


def gen_many_overloads(n: int) -> tuple[str, str]:
    lines = [f"class T{i} {{}}" for i in range(n)]
    lines.append("class ManyOverloads {")
    for i in range(n):
        lines.append(f"    static int foo(T{i} x) {{ return {i}; }}")
    # Split calls across chunks to stay clear of bytecode method length limits at large N.
    chunk = 100
    call_methods = []
    for start in range(0, n, chunk):
        end = min(n, start + chunk)
        body = " + ".join(f"foo(new T{i}())" for i in range(start, end))
        cname = f"call{start // chunk}"
        lines.append(f"    static int {cname}() {{ return {body}; }}")
        call_methods.append(f"{cname}()")
    total_expr = " + ".join(call_methods) if call_methods else "0"
    lines.append(f"    static int run() {{ return {total_expr}; }}")
    lines.append("}")
    return "ManyOverloads.java", "\n".join(lines) + "\n"


GENERATORS: dict[str, Callable[[int], tuple[str, str]]] = {
    "nested_generic_calls": gen_nested_generic_calls,
    "diamond_interfaces": gen_diamond_interfaces,
    "deep_conditionals": gen_deep_conditionals,
    "inheritance_chain": gen_inheritance_chain,
    "many_overloads": gen_many_overloads,
}

DEFAULT_SIZES: dict[str, list[int]] = {
    "nested_generic_calls": [4, 8, 12, 16, 20],
    "diamond_interfaces": [4, 8, 10, 12],
    "deep_conditionals": [16, 32, 64, 128],
    "inheritance_chain": [25, 50, 100, 200],
    "many_overloads": [50, 100, 200, 400],
}

QUICK_SIZES: dict[str, list[int]] = {
    "nested_generic_calls": [4, 8, 12],
    "diamond_interfaces": [4, 6, 8],
    "deep_conditionals": [16, 32, 64],
    "inheritance_chain": [25, 50, 100],
    "many_overloads": [25, 50, 100],
}


# ---------------------------------------------------------------------------
# Process measurement & bytecode comparison
# ---------------------------------------------------------------------------

def run_measured(
    cmd: list[str],
    env: dict[str, str],
    timeout: float,
    timer: str,
) -> dict:
    """Execute cmd and return wall_s, cpu_s, instructions, max_rss_kb, rc, stderr, timed_out."""
    wrapped = cmd
    perf_out: pathlib.Path | None = None
    time_out: pathlib.Path | None = None

    with tempfile.TemporaryDirectory(prefix="scale_m_") as mdir:
        if timer == "perf":
            perf_out = pathlib.Path(mdir) / "perf.csv"
            wrapped = [
                "perf", "stat", "-x,", "-o", str(perf_out),
                "-e", "instructions,task-clock", "--",
            ] + cmd
        elif timer == "gtime":
            time_out = pathlib.Path(mdir) / "time.txt"
            wrapped = [
                "/usr/bin/time", "-o", str(time_out),
                "-f", "USER=%U\nSYS=%S\nRSS=%M", "--",
            ] + cmd

        t0 = time.perf_counter()
        proc = subprocess.Popen(
            wrapped,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
        )
        timed_out = False
        ru = None
        stdout_b = b""
        stderr_b = b""
        try:
            deadline = t0 + timeout
            while True:
                pid, status, rusage = os.wait4(proc.pid, os.WNOHANG)
                if pid == proc.pid:
                    ru = rusage
                    rc = os.waitstatus_to_exitcode(status)
                    proc.returncode = rc
                    break
                if time.perf_counter() >= deadline:
                    timed_out = True
                    proc.kill()
                    _, status, rusage = os.wait4(proc.pid, 0)
                    ru = rusage
                    rc = os.waitstatus_to_exitcode(status)
                    proc.returncode = rc
                    break
                time.sleep(0.005)
            if proc.stdout is not None:
                stdout_b = proc.stdout.read()
                proc.stdout.close()
            if proc.stderr is not None:
                stderr_b = proc.stderr.read()
                proc.stderr.close()
        except Exception:
            if proc.poll() is None:
                proc.kill()
                try:
                    os.wait4(proc.pid, 0)
                except ChildProcessError:
                    pass
            raise

        wall_s = time.perf_counter() - t0
        cpu_s = (ru.ru_utime + ru.ru_stime) if ru is not None else wall_s
        max_rss_kb = ru.ru_maxrss if ru is not None else 0
        # macOS reports ru_maxrss in bytes; Linux reports kilobytes.
        if platform.system() == "Darwin" and max_rss_kb > 0:
            max_rss_kb = max_rss_kb // 1024

        instructions: int | None = None
        if perf_out is not None and perf_out.is_file():
            for line in perf_out.read_text(errors="replace").splitlines():
                parts = line.split(",")
                if len(parts) >= 3 and "instructions" in parts[2]:
                    try:
                        instructions = int(parts[0])
                    except ValueError:
                        instructions = None
                elif len(parts) >= 3 and "task-clock" in parts[2]:
                    try:
                        # task-clock is reported in milliseconds.
                        cpu_s = float(parts[0]) / 1000.0
                    except ValueError:
                        pass
        elif time_out is not None and time_out.is_file():
            kv: dict[str, str] = {}
            for line in time_out.read_text(errors="replace").splitlines():
                if "=" in line:
                    k, v = line.split("=", 1)
                    kv[k.strip()] = v.strip()
            if "USER" in kv and "SYS" in kv:
                try:
                    cpu_s = float(kv["USER"]) + float(kv["SYS"])
                except ValueError:
                    pass
            if "RSS" in kv:
                try:
                    max_rss_kb = int(kv["RSS"])
                except ValueError:
                    pass

        return {
            "rc": rc,
            "timed_out": timed_out,
            "wall_s": round(wall_s, 6),
            "cpu_s": round(cpu_s, 6),
            "instructions": instructions,
            "max_rss_kb": int(max_rss_kb),
            "stdout": stdout_b.decode("utf-8", "replace"),
            "stderr": stderr_b.decode("utf-8", "replace"),
        }


def collect_classes(out_dir: pathlib.Path) -> dict[str, bytes]:
    classes: dict[str, bytes] = {}
    if not out_dir.is_dir():
        return classes
    for p in sorted(out_dir.rglob("*.class")):
        rel = p.relative_to(out_dir).as_posix()
        classes[rel] = p.read_bytes()
    return classes


def compare_classes(ref: dict[str, bytes], got: dict[str, bytes]) -> dict:
    ref_keys = set(ref.keys())
    got_keys = set(got.keys())
    identical = 0
    differing = 0
    for k in sorted(ref_keys & got_keys):
        if ref[k] == got[k]:
            identical += 1
        else:
            differing += 1
    missing = len(ref_keys - got_keys)
    extra = len(got_keys - ref_keys)
    if differing == 0 and missing == 0 and extra == 0 and identical > 0:
        status = "EXACT"
    else:
        parts = []
        if differing:
            parts.append(f"diff={differing}")
        if missing:
            parts.append(f"miss={missing}")
        if extra:
            parts.append(f"extra={extra}")
        if not parts and identical == 0:
            parts.append("empty")
        status = "DIFF(" + ",".join(parts) + ")"
    return {
        "status": status,
        "identical": identical,
        "differing": differing,
        "missing": missing,
        "extra": extra,
    }


def parse_tier(stderr: str) -> str:
    m = re.search(r"\[redeye\]\s+tier=(\S+)", stderr)
    if m:
        return m.group(1)
    return "unknown"


# ---------------------------------------------------------------------------
# Scaling exponent computation
# ---------------------------------------------------------------------------

def fit_exponent(points: list[tuple[int, float | int | None]]) -> dict:
    clean = [(n, float(y)) for n, y in points if n > 0 and y is not None and y > 0]
    if len(clean) < 2:
        return {"ols": None, "r2": None, "peak": None, "n_points": len(clean)}
    clean.sort(key=lambda t: t[0])
    xs = [math.log(n) for n, _ in clean]
    ys = [math.log(y) for _, y in clean]
    if len(set(xs)) < 2:
        return {"ols": None, "r2": None, "peak": None, "n_points": len(clean)}
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx
    intercept = my - slope * mx
    sst = sum((y - my) ** 2 for y in ys)
    sse = sum((y - (intercept + slope * x)) ** 2 for x, y in zip(xs, ys))
    r2 = 1.0 - (sse / sst) if sst > 0 else 1.0

    # Peak adjacent-pair exponent over the top interval where startup noise is smallest.
    peak = None
    dx = xs[-1] - xs[-2]
    if dx > 0:
        peak = (ys[-1] - ys[-2]) / dx
    return {
        "ols": round(slope, 3),
        "r2": round(r2, 3),
        "peak": round(peak, 3) if peak is not None else None,
        "n_points": len(clean),
    }


def median_runs(samples: list[dict]) -> dict:
    if len(samples) == 1:
        return samples[0]
    base = dict(samples[-1])
    base["wall_s"] = round(statistics.median(s["wall_s"] for s in samples), 6)
    base["cpu_s"] = round(statistics.median(s["cpu_s"] for s in samples), 6)
    instrs = [s["instructions"] for s in samples if s["instructions"] is not None]
    base["instructions"] = int(statistics.median(instrs)) if instrs else None
    base["max_rss_kb"] = int(statistics.median(s["max_rss_kb"] for s in samples))
    return base


# ---------------------------------------------------------------------------
# Benchmarking & formatting
# ---------------------------------------------------------------------------

def parse_sizes_spec(spec: str | None, shapes: list[str], quick: bool) -> dict[str, list[int]]:
    base = {s: list(QUICK_SIZES[s] if quick else DEFAULT_SIZES[s]) for s in shapes}
    if not spec:
        return base
    if "=" not in spec:
        vals = [int(x.strip()) for x in spec.split(",") if x.strip()]
        return {s: vals for s in shapes}
    for entry in spec.split(";"):
        entry = entry.strip()
        if not entry:
            continue
        name, raw_vals = entry.split("=", 1)
        name = name.strip()
        if name not in GENERATORS:
            sys.exit(f"scale_bench.py: unknown shape in --sizes: {name}")
        base[name] = [int(x.strip()) for x in raw_vals.split(",") if x.strip()]
    return base


def bench_one(
    shape: str,
    n: int,
    root: pathlib.Path,
    java_home: pathlib.Path,
    release: int,
    redeye: pathlib.Path | None,
    timeout: float,
    timer: str,
    runs: int,
) -> dict:
    case_dir = root / f"{shape}_n{n}"
    src_dir = case_dir / "src"
    javac_out = case_dir / "javac_out"
    redeye_out = case_dir / "redeye_out"
    src_dir.mkdir(parents=True, exist_ok=True)
    javac_out.mkdir(parents=True, exist_ok=True)
    if redeye is not None:
        redeye_out.mkdir(parents=True, exist_ok=True)

    fname, src_text = GENERATORS[shape](n)
    java_file = src_dir / fname
    java_file.write_text(src_text, encoding="utf-8")
    src_bytes = len(src_text.encode("utf-8"))

    env = dict(os.environ, JAVA_HOME=str(java_home))
    javac_bin = str(java_home / "bin" / "javac")
    javac_cmd = [
        javac_bin, "-proc:none", "-implicit:none", "-encoding", "UTF-8",
        "--release", str(release), "-d", str(javac_out), str(java_file),
    ]

    javac_samples = []
    for _ in range(runs):
        shutil.rmtree(javac_out, ignore_errors=True)
        javac_out.mkdir(parents=True, exist_ok=True)
        res = run_measured(javac_cmd, env, timeout, timer)
        javac_samples.append(res)
        if res["timed_out"] or res["rc"] != 0:
            break
    javac_res = median_runs(javac_samples)
    javac_classes = collect_classes(javac_out) if (javac_res["rc"] == 0 and not javac_res["timed_out"]) else {}

    rec: dict = {
        "shape": shape,
        "n": n,
        "src_bytes": src_bytes,
        "javac": {
            "status": "timeout" if javac_res["timed_out"] else ("ok" if javac_res["rc"] == 0 else f"rc={javac_res['rc']}"),
            "rc": javac_res["rc"],
            "wall_s": javac_res["wall_s"],
            "cpu_s": javac_res["cpu_s"],
            "instructions": javac_res["instructions"],
            "max_rss_kb": javac_res["max_rss_kb"],
            "classes": len(javac_classes),
        },
        "redeye": None,
        "bytes": None,
        "cpu_ratio": None,
    }
    if javac_res["rc"] != 0 and not javac_res["timed_out"]:
        first_err = javac_res["stderr"].strip().splitlines()
        rec["javac"]["error"] = first_err[0][:160] if first_err else ""

    if redeye is not None:
        rd_env = dict(env, REDEYE_TRACE="1")
        rd_cmd = [
            str(redeye), "-proc:none", "-implicit:none", "-encoding", "UTF-8",
            "--release", str(release), "-d", str(redeye_out), str(java_file),
        ]
        rd_samples = []
        for _ in range(runs):
            shutil.rmtree(redeye_out, ignore_errors=True)
            redeye_out.mkdir(parents=True, exist_ok=True)
            res = run_measured(rd_cmd, rd_env, timeout, timer)
            rd_samples.append(res)
            if res["timed_out"] or res["rc"] != 0:
                break
        rd_res = median_runs(rd_samples)
        rd_classes = collect_classes(redeye_out) if (rd_res["rc"] == 0 and not rd_res["timed_out"]) else {}
        tier = parse_tier(rd_res["stderr"])
        rec["redeye"] = {
            "status": "timeout" if rd_res["timed_out"] else ("ok" if rd_res["rc"] == 0 else f"rc={rd_res['rc']}"),
            "rc": rd_res["rc"],
            "tier": tier,
            "wall_s": rd_res["wall_s"],
            "cpu_s": rd_res["cpu_s"],
            "instructions": rd_res["instructions"],
            "max_rss_kb": rd_res["max_rss_kb"],
            "classes": len(rd_classes),
        }
        if rd_res["rc"] != 0 and not rd_res["timed_out"]:
            first_err = rd_res["stderr"].strip().splitlines()
            rec["redeye"]["error"] = first_err[0][:160] if first_err else ""

        if javac_res["rc"] == 0 and not javac_res["timed_out"] and rd_res["rc"] == 0 and not rd_res["timed_out"]:
            rec["bytes"] = compare_classes(javac_classes, rd_classes)
            if javac_res["cpu_s"] > 0:
                rec["cpu_ratio"] = round(rd_res["cpu_s"] / javac_res["cpu_s"], 3)

    return rec


def compute_exponents(results: list[dict], shapes: list[str], with_redeye: bool) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for shape in shapes:
        rows = [r for r in results if r["shape"] == shape]
        j_cpu = [(r["n"], r["javac"]["cpu_s"]) for r in rows if r["javac"]["status"] == "ok"]
        j_wall = [(r["n"], r["javac"]["wall_s"]) for r in rows if r["javac"]["status"] == "ok"]
        j_ins = [(r["n"], r["javac"]["instructions"]) for r in rows if r["javac"]["status"] == "ok"]
        entry: dict = {
            "javac_cpu": fit_exponent(j_cpu),
            "javac_wall": fit_exponent(j_wall),
            "javac_instr": fit_exponent(j_ins),
        }
        if with_redeye:
            r_cpu = [
                (r["n"], r["redeye"]["cpu_s"])
                for r in rows if r["redeye"] is not None and r["redeye"]["status"] == "ok"
            ]
            r_wall = [
                (r["n"], r["redeye"]["wall_s"])
                for r in rows if r["redeye"] is not None and r["redeye"]["status"] == "ok"
            ]
            r_ins = [
                (r["n"], r["redeye"]["instructions"])
                for r in rows if r["redeye"] is not None and r["redeye"]["status"] == "ok"
            ]
            entry["redeye_cpu"] = fit_exponent(r_cpu)
            entry["redeye_wall"] = fit_exponent(r_wall)
            entry["redeye_instr"] = fit_exponent(r_ins)
        out[shape] = entry
    return out


def fmt_num(val: float | None, digits: int = 3) -> str:
    if val is None:
        return "-"
    return f"{val:.{digits}f}"


def fmt_instr(val: int | None) -> str:
    if val is None:
        return "-"
    if val >= 1_000_000_000:
        return f"{val / 1e9:.2f}B"
    if val >= 1_000_000:
        return f"{val / 1e6:.1f}M"
    if val >= 1_000:
        return f"{val / 1e3:.1f}K"
    return str(val)


def render_markdown(report: dict) -> str:
    meta = report["metadata"]
    with_redeye = meta["redeye"] is not None
    lines = [
        f"# Redeye Scale Benchmark (release {meta['release']}, JDK {meta['java_version']}, timer={meta['timer']})",
        "",
    ]
    if with_redeye:
        lines.append(
            "| shape | N | src B | cls | javac wall | javac cpu | javac instr "
            "| redeye wall | redeye cpu | redeye instr | cpu rd/jc | tier | bytes |"
        )
        lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|")
    else:
        lines.append("| shape | N | src B | cls | javac status | javac wall | javac cpu | javac instr | rss KB |")
        lines.append("|---|---:|---:|---:|---|---:|---:|---:|---:|")

    for r in report["results"]:
        j = r["javac"]
        if with_redeye:
            rd = r["redeye"]
            j_wall = fmt_num(j["wall_s"]) if j["status"] == "ok" else j["status"]
            j_cpu = fmt_num(j["cpu_s"]) if j["status"] == "ok" else "-"
            j_ins = fmt_instr(j["instructions"]) if j["status"] == "ok" else "-"
            r_wall = fmt_num(rd["wall_s"]) if rd["status"] == "ok" else rd["status"]
            r_cpu = fmt_num(rd["cpu_s"]) if rd["status"] == "ok" else "-"
            r_ins = fmt_instr(rd["instructions"]) if rd["status"] == "ok" else "-"
            ratio = fmt_num(r["cpu_ratio"], 2)
            bstat = r["bytes"]["status"] if r["bytes"] is not None else "-"
            lines.append(
                f"| `{r['shape']}` | {r['n']} | {r['src_bytes']} | {j['classes']} "
                f"| {j_wall} | {j_cpu} | {j_ins} "
                f"| {r_wall} | {r_cpu} | {r_ins} | {ratio} | {rd['tier']} | {bstat} |"
            )
        else:
            lines.append(
                f"| `{r['shape']}` | {r['n']} | {r['src_bytes']} | {j['classes']} "
                f"| {j['status']} | {fmt_num(j['wall_s'])} | {fmt_num(j['cpu_s'])} "
                f"| {fmt_instr(j['instructions'])} | {j['max_rss_kb']} |"
            )

    lines.extend(["", "## Scaling Exponents (log-log OLS / peak)", ""])
    if with_redeye:
        lines.append(
            "| shape | javac cpu (r2) | javac instr (r2) "
            "| redeye cpu (r2) | redeye instr (r2) | redeye peak (instr/cpu) |"
        )
        lines.append("|---|---:|---:|---:|---:|---:|")
        for shape, ex in report["exponents"].items():
            jc = ex["javac_cpu"]
            ji = ex["javac_instr"]
            rc = ex["redeye_cpu"]
            ri = ex["redeye_instr"]
            peak = ri["peak"] if ri["peak"] is not None else rc["peak"]
            lines.append(
                f"| `{shape}` "
                f"| {fmt_num(jc['ols'], 2)} ({fmt_num(jc['r2'], 2)}) "
                f"| {fmt_num(ji['ols'], 2)} ({fmt_num(ji['r2'], 2)}) "
                f"| {fmt_num(rc['ols'], 2)} ({fmt_num(rc['r2'], 2)}) "
                f"| {fmt_num(ri['ols'], 2)} ({fmt_num(ri['r2'], 2)}) "
                f"| {fmt_num(peak, 2)} |"
            )
    else:
        lines.append("| shape | javac wall (r2) | javac cpu (r2) | javac instr (r2) | javac peak |")
        lines.append("|---|---:|---:|---:|---:|")
        for shape, ex in report["exponents"].items():
            jw = ex["javac_wall"]
            jc = ex["javac_cpu"]
            ji = ex["javac_instr"]
            peak = ji["peak"] if ji["peak"] is not None else jc["peak"]
            lines.append(
                f"| `{shape}` "
                f"| {fmt_num(jw['ols'], 2)} ({fmt_num(jw['r2'], 2)}) "
                f"| {fmt_num(jc['ols'], 2)} ({fmt_num(jc['r2'], 2)}) "
                f"| {fmt_num(ji['ols'], 2)} ({fmt_num(ji['r2'], 2)}) "
                f"| {fmt_num(peak, 2)} |"
            )
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="Scale benchmark comparing redeye vs javac 24.")
    ap.add_argument("--redeye", type=pathlib.Path, help="Path to redeye executable.")
    ap.add_argument("--javac-only", action="store_true", help="Benchmark javac only (skip redeye).")
    ap.add_argument(
        "--shapes",
        default=",".join(GENERATORS.keys()),
        help=f"Comma-separated shapes (default: {','.join(GENERATORS.keys())}).",
    )
    ap.add_argument(
        "--sizes",
        default=None,
        help="Size list (e.g. '4,8,12') or per-shape 'shape=4,8;other=10,20'.",
    )
    ap.add_argument("--quick", action="store_true", help="Use smaller sizes for a quick smoke check.")
    ap.add_argument("--release", type=int, default=24, help="Java --release level (default: 24).")
    ap.add_argument("--timeout", type=float, default=30.0, help="Per-invocation timeout in seconds.")
    ap.add_argument("--runs", type=int, default=1, help="Repetitions per point (takes median).")
    ap.add_argument("--timer", choices=("auto", "perf", "gtime", "py"), default="auto")
    ap.add_argument("--format", choices=("markdown", "json", "both"), default="markdown")
    ap.add_argument("--output", type=pathlib.Path, help="Optional file path to save the report.")
    ap.add_argument("--keep-dir", type=pathlib.Path, help="Directory to retain generated sources/classes.")
    args = ap.parse_args()

    if not args.javac_only and args.redeye is None:
        ap.error("--redeye is required unless --javac-only is specified")
    redeye: pathlib.Path | None = None
    if not args.javac_only and args.redeye is not None:
        redeye = args.redeye.resolve()
        if not redeye.is_file():
            sys.exit(f"scale_bench.py: redeye binary not found: {redeye}")

    shapes = [s.strip() for s in args.shapes.split(",") if s.strip()]
    for s in shapes:
        if s not in GENERATORS:
            sys.exit(f"scale_bench.py: unknown shape '{s}' (valid: {', '.join(GENERATORS)})")

    sizes_map = parse_sizes_spec(args.sizes, shapes, args.quick)
    java_home = detect_java_home()
    java_major, java_ver = detect_java_version(java_home)
    timer = detect_timer(args.timer)

    def run_all(root: pathlib.Path) -> list[dict]:
        rows = []
        for shape in shapes:
            for n in sizes_map[shape]:
                rec = bench_one(
                    shape=shape,
                    n=n,
                    root=root,
                    java_home=java_home,
                    release=args.release,
                    redeye=redeye,
                    timeout=args.timeout,
                    timer=timer,
                    runs=max(1, args.runs),
                )
                rows.append(rec)
        return rows

    if args.keep_dir is not None:
        args.keep_dir.mkdir(parents=True, exist_ok=True)
        results = run_all(args.keep_dir)
    else:
        with tempfile.TemporaryDirectory(prefix="redeye_scale_") as tmp:
            results = run_all(pathlib.Path(tmp))

    exponents = compute_exponents(results, shapes, with_redeye=redeye is not None)
    report = {
        "metadata": {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "platform": f"{platform.system()}-{platform.machine()}",
            "java_version": java_ver,
            "java_major": java_major,
            "release": args.release,
            "redeye": str(redeye) if redeye is not None else None,
            "timer": timer,
            "runs": max(1, args.runs),
            "timeout_s": args.timeout,
        },
        "results": results,
        "exponents": exponents,
    }

    md = render_markdown(report)
    js = json.dumps(report, indent=2) + "\n"
    if args.format == "markdown":
        rendered = md
    elif args.format == "json":
        rendered = js
    else:
        rendered = md + "\n```json\n" + js + "```\n"

    sys.stdout.write(rendered)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
