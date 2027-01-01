#!/usr/bin/env python3
"""Compare two corpus run JSON reports and render a markdown summary table.

Accepts JSON files emitted by ``tools/corpus/corpus.py rd --json-out`` (for
both full ``repos.tsv`` and ``val_round*.tsv`` runs) as well as bare lists of
per-repo result objects. Uses only the Python standard library.

Examples:
  # Compare baseline vs candidate (exits 1 on any regression)
  python3 tools/corpus/compare_runs.py baseline.json candidate.json

  # Allow regressions while still printing the report
  python3 tools/corpus/compare_runs.py baseline.json candidate.json --allow-regress

  # Custom labels, include unchanged repos, and emit machine-readable JSON diff
  python3 tools/corpus/compare_runs.py base.json cand.json \\
      --base-label wave1 --cand-label wave2 --show-unchanged --json-out diff.json
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import pathlib
import sys
from typing import Any, Sequence


@dataclasses.dataclass(frozen=True)
class RepoResult:
    repo: str
    rc: int | None
    tier: str
    tier_kind: str  # "Hottest", "Mixed", "Normal", or "Crash"
    files: int
    classes: int
    files_native: int
    files_javac: int
    differ: int
    extra: int
    diff_classes: tuple[str, ...]
    extra_classes: tuple[str, ...]
    identical: bool
    secs: float | None
    cpu_s: float | None
    why: str
    timed_out: bool = False

    @property
    def is_crash(self) -> bool:
        return self.timed_out or self.rc != 0

    @property
    def is_timeout(self) -> bool:
        return self.timed_out or self.rc == -9


@dataclasses.dataclass(frozen=True)
class RunSummary:
    total_repos: int
    hottest: int
    hottest_identical: int
    mixed: int
    mixed_identical: int
    normal: int
    crashes: int
    files_native: int
    files_javac: int
    classes_differ: int
    classes_extra: int
    secs_total: float | None
    cpu_s_total: float | None

    @property
    def total_files(self) -> int:
        return self.files_native + self.files_javac

    @property
    def native_pct(self) -> float:
        return (100.0 * self.files_native / self.total_files) if self.total_files else 0.0


@dataclasses.dataclass(frozen=True)
class RepoComparison:
    repo: str
    base: RepoResult
    cand: RepoResult
    differ_delta: int
    extra_delta: int
    native_delta: int
    javac_delta: int
    files_delta: int
    classes_delta: int
    secs_delta: float | None
    cpu_delta: float | None
    tier_flip: bool
    native_to_javac: bool
    javac_to_native: bool
    new_crash: bool
    fixed_crash: bool
    lost_identical: bool
    gained_identical: bool
    regression_reasons: tuple[str, ...]
    improvement_reasons: tuple[str, ...]
    shift_reasons: tuple[str, ...]

    @property
    def is_regression(self) -> bool:
        return bool(self.regression_reasons)

    @property
    def is_improvement(self) -> bool:
        return bool(self.improvement_reasons) and not self.is_regression

    @property
    def status(self) -> str:
        if self.is_regression:
            return "REGRESS"
        if self.is_improvement:
            return "IMPROVED"
        if self.tier_flip:
            return "TIER-FLIP"
        if self.shift_reasons:
            return "SHIFT"
        return "UNCHANGED"


@dataclasses.dataclass(frozen=True)
class RunComparison:
    base_label: str
    cand_label: str
    base_summary: RunSummary
    cand_summary: RunSummary
    common_base_summary: RunSummary
    common_cand_summary: RunSummary
    comparisons: tuple[RepoComparison, ...]
    added: tuple[RepoResult, ...]
    removed: tuple[RepoResult, ...]

    @property
    def regressions(self) -> list[RepoComparison]:
        return [c for c in self.comparisons if c.is_regression]

    @property
    def improvements(self) -> list[RepoComparison]:
        return [c for c in self.comparisons if c.is_improvement]

    @property
    def shifts(self) -> list[RepoComparison]:
        return [c for c in self.comparisons if c.status in ("TIER-FLIP", "SHIFT")]

    @property
    def unchanged(self) -> list[RepoComparison]:
        return [c for c in self.comparisons if c.status == "UNCHANGED"]

    @property
    def has_regressions(self) -> bool:
        return any(c.is_regression for c in self.comparisons)


def _as_int(val: Any, default: int = 0) -> int:
    if val is None or isinstance(val, bool):
        return default
    return int(val)


def _as_opt_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    return float(val)


def _infer_tier_kind(row: dict[str, Any], tier: str, *, is_crash: bool = False) -> str:
    if row.get("hottest") is True:
        return "Hottest"
    if row.get("mixed") is True:
        return "Mixed"
    if row.get("normal") is True:
        return "Normal"
    if is_crash:
        return "Crash"
    parts = [p.strip() for p in tier.split(",") if p.strip()]
    last_tier = parts[-1] if parts else ""
    if last_tier == "Hottest":
        return "Hottest"
    if last_tier.startswith("Hottest+"):
        return "Mixed"
    return "Normal"


def _infer_native_javac(
    row: dict[str, Any],
    tier: str,
    tier_kind: str,
    files: int,
) -> tuple[int, int]:
    has_native = "files_native" in row and row["files_native"] is not None
    has_javac = "files_javac" in row and row["files_javac"] is not None
    if has_native and has_javac:
        return _as_int(row["files_native"]), _as_int(row["files_javac"])
    if has_native:
        fn = _as_int(row["files_native"])
        return fn, max(0, files - fn)
    if has_javac:
        fj = _as_int(row["files_javac"])
        return max(0, files - fj), fj
    if tier_kind == "Hottest":
        return files, 0
    if tier_kind == "Mixed" and "=" in tier:
        try:
            k_javac = int(tier.rsplit("=", 1)[1])
            return max(0, files - k_javac), k_javac
        except ValueError:
            pass
    return 0, files


def _normalize_row(raw: Any, source: str) -> RepoResult:
    if not isinstance(raw, dict):
        raise ValueError(f"{source}: expected object for repo result, got {type(raw).__name__}")
    repo = raw.get("repo")
    if not isinstance(repo, str) or not repo.strip():
        raise ValueError(f"{source}: repo result missing non-empty string 'repo'")
    repo = repo.strip()
    timed_out = raw.get("timed_out") is True
    if "rc" not in raw:
        rc: int | None = None if timed_out else 0
    elif raw["rc"] is None:
        rc = None
    else:
        rc = _as_int(raw["rc"], 0)
    is_crash = timed_out or rc != 0
    tier = str(raw.get("tier") or "")
    tier_kind = _infer_tier_kind(raw, tier, is_crash=is_crash)

    raw_files = raw.get("files")
    if raw_files is None:
        inferred_total = _as_int(raw.get("files_native"), 0) + _as_int(raw.get("files_javac"), 0)
        files = inferred_total
    else:
        files = _as_int(raw_files, 0)

    files_native, files_javac = _infer_native_javac(raw, tier, tier_kind, files)
    if raw_files is None:
        files = files_native + files_javac

    classes = _as_int(raw.get("classes"), 0)
    differ = _as_int(raw.get("differ"), 0)
    extra = _as_int(raw.get("extra"), 0)
    diff_classes = tuple(str(x) for x in (raw.get("diff_classes") or ()))
    extra_classes = tuple(str(x) for x in (raw.get("extra_classes") or ()))

    if is_crash:
        identical = False
    elif "identical" in raw and isinstance(raw["identical"], bool):
        identical = raw["identical"]
    else:
        identical = differ == 0 and extra == 0

    secs = _as_opt_float(raw.get("secs"))
    cpu_raw = raw.get("cpu_s") if "cpu_s" in raw else raw.get("cpu_secs")
    cpu_s = _as_opt_float(cpu_raw)
    why = str(raw.get("why") or "")

    return RepoResult(
        repo=repo,
        rc=rc,
        tier=tier,
        tier_kind=tier_kind,
        files=files,
        classes=classes,
        files_native=files_native,
        files_javac=files_javac,
        differ=differ,
        extra=extra,
        diff_classes=diff_classes,
        extra_classes=extra_classes,
        identical=identical,
        secs=secs,
        cpu_s=cpu_s,
        why=why,
        timed_out=timed_out,
    )


def normalize_run(data: Any, source: str = "<input>") -> dict[str, RepoResult]:
    """Normalize a corpus JSON payload into a mapping of repo name -> RepoResult."""
    if isinstance(data, list):
        raw_results = data
    elif isinstance(data, dict):
        if "results" not in data or not isinstance(data["results"], list):
            raise ValueError(f"{source}: expected object with list 'results' (or a bare list)")
        raw_results = data["results"]
    else:
        raise ValueError(f"{source}: expected JSON object or array, got {type(data).__name__}")

    out: dict[str, RepoResult] = {}
    for entry in raw_results:
        res = _normalize_row(entry, source)
        if res.repo in out:
            raise ValueError(f"{source}: duplicate repo entry {res.repo!r}")
        out[res.repo] = res
    return out


def load_run(path: pathlib.Path) -> dict[str, RepoResult]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return normalize_run(data, source=str(path))


def summarize_results(results: Sequence[RepoResult]) -> RunSummary:
    hottest = sum(1 for r in results if r.tier_kind == "Hottest")
    hottest_id = sum(1 for r in results if r.tier_kind == "Hottest" and r.identical)
    mixed = sum(1 for r in results if r.tier_kind == "Mixed")
    mixed_id = sum(1 for r in results if r.tier_kind == "Mixed" and r.identical)
    normal = sum(1 for r in results if r.tier_kind == "Normal")
    crashes = sum(1 for r in results if r.is_crash)
    files_native = sum(r.files_native for r in results)
    files_javac = sum(r.files_javac for r in results)
    classes_differ = sum(r.differ for r in results)
    classes_extra = sum(r.extra for r in results)

    secs_vals = [r.secs for r in results if r.secs is not None]
    cpu_vals = [r.cpu_s for r in results if r.cpu_s is not None]
    secs_total = round(sum(secs_vals), 2) if secs_vals else None
    cpu_s_total = round(sum(cpu_vals), 2) if cpu_vals else None

    return RunSummary(
        total_repos=len(results),
        hottest=hottest,
        hottest_identical=hottest_id,
        mixed=mixed,
        mixed_identical=mixed_id,
        normal=normal,
        crashes=crashes,
        files_native=files_native,
        files_javac=files_javac,
        classes_differ=classes_differ,
        classes_extra=classes_extra,
        secs_total=secs_total,
        cpu_s_total=cpu_s_total,
    )


def _compare_one(base: RepoResult, cand: RepoResult) -> RepoComparison:
    differ_delta = cand.differ - base.differ
    extra_delta = cand.extra - base.extra
    native_delta = cand.files_native - base.files_native
    javac_delta = cand.files_javac - base.files_javac
    files_delta = cand.files - base.files
    classes_delta = cand.classes - base.classes
    secs_delta = round(cand.secs - base.secs, 2) if (base.secs is not None and cand.secs is not None) else None
    cpu_delta = round(cand.cpu_s - base.cpu_s, 2) if (base.cpu_s is not None and cand.cpu_s is not None) else None

    tier_flip = base.tier_kind != cand.tier_kind
    native_to_javac = javac_delta > 0 and native_delta < 0
    javac_to_native = native_delta > 0 and javac_delta < 0
    new_crash = (not base.is_crash) and cand.is_crash
    fixed_crash = base.is_crash and (not cand.is_crash)
    lost_identical = base.identical and (not cand.identical)
    gained_identical = (not base.identical) and cand.identical

    regress: list[str] = []
    if cand.differ > 0 and (base.differ == 0 or cand.differ > base.differ):
        regress.append(f"differ:{base.differ}->{cand.differ}")
    if cand.extra > 0 and (base.extra == 0 or cand.extra > base.extra):
        regress.append(f"extra:{base.extra}->{cand.extra}")
    if new_crash:
        label = "timeout" if cand.is_timeout else "crash"
        regress.append(f"{label}:rc={_fmt_rc(base)}->{_fmt_rc(cand)}")
    if lost_identical:
        regress.append("lost-identical")

    improve: list[str] = []
    if cand.differ < base.differ:
        improve.append(f"differ:{base.differ}->{cand.differ}")
    if cand.extra < base.extra:
        improve.append(f"extra:{base.extra}->{cand.extra}")
    if fixed_crash:
        improve.append(f"crash-fixed:rc={_fmt_rc(base)}->{_fmt_rc(cand)}")
    if gained_identical:
        improve.append("gained-identical")

    shifts: list[str] = []
    if tier_flip:
        shifts.append(f"tier:{base.tier_kind}->{cand.tier_kind}")
    elif base.tier != cand.tier:
        shifts.append(f"tier:{base.tier or base.tier_kind}->{cand.tier or cand.tier_kind}")
    if native_to_javac:
        shifts.append(f"native->javac:{native_delta:+d}/{javac_delta:+d}")
    elif javac_to_native:
        shifts.append(f"javac->native:{native_delta:+d}/{javac_delta:+d}")
    elif native_delta != 0 or javac_delta != 0:
        shifts.append(f"files:{native_delta:+d}nat/{javac_delta:+d}javac")
    elif files_delta != 0:
        shifts.append(f"files:{files_delta:+d}")
    if base.is_crash and cand.is_crash and (base.rc != cand.rc or base.timed_out != cand.timed_out):
        shifts.append(f"rc:{_fmt_rc(base)}->{_fmt_rc(cand)}")

    return RepoComparison(
        repo=base.repo,
        base=base,
        cand=cand,
        differ_delta=differ_delta,
        extra_delta=extra_delta,
        native_delta=native_delta,
        javac_delta=javac_delta,
        files_delta=files_delta,
        classes_delta=classes_delta,
        secs_delta=secs_delta,
        cpu_delta=cpu_delta,
        tier_flip=tier_flip,
        native_to_javac=native_to_javac,
        javac_to_native=javac_to_native,
        new_crash=new_crash,
        fixed_crash=fixed_crash,
        lost_identical=lost_identical,
        gained_identical=gained_identical,
        regression_reasons=tuple(regress),
        improvement_reasons=tuple(improve),
        shift_reasons=tuple(shifts),
    )


def compare_runs(
    base: dict[str, RepoResult],
    cand: dict[str, RepoResult],
    *,
    base_label: str = "baseline",
    cand_label: str = "candidate",
    only: set[str] | None = None,
) -> RunComparison:
    """Compare normalized baseline and candidate corpus runs."""
    if only is not None:
        base = {k: v for k, v in base.items() if k in only}
        cand = {k: v for k, v in cand.items() if k in only}

    common_names = sorted(set(base) & set(cand))
    added_names = sorted(set(cand) - set(base))
    removed_names = sorted(set(base) - set(cand))

    comparisons = tuple(_compare_one(base[n], cand[n]) for n in common_names)
    added = tuple(cand[n] for n in added_names)
    removed = tuple(base[n] for n in removed_names)

    return RunComparison(
        base_label=base_label,
        cand_label=cand_label,
        base_summary=summarize_results(list(base.values())),
        cand_summary=summarize_results(list(cand.values())),
        common_base_summary=summarize_results([base[n] for n in common_names]),
        common_cand_summary=summarize_results([cand[n] for n in common_names]),
        comparisons=comparisons,
        added=added,
        removed=removed,
    )


def _md_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ").strip()


def _fmt_signed_int(val: int) -> str:
    return f"{val:+d}" if val != 0 else "0"


def _fmt_opt_float(val: float | None, *, signed: bool = False) -> str:
    if val is None:
        return "—"
    if signed:
        return f"{val:+.2f}" if val != 0 else "0.00"
    return f"{val:.2f}"


def _fmt_rc(res: RepoResult) -> str:
    if res.timed_out:
        return "TIMEOUT"
    return "None" if res.rc is None else str(res.rc)


def _fmt_tier(res: RepoResult) -> str:
    return res.tier if res.tier else res.tier_kind


def _fmt_time_delta(comp: RepoComparison, *, show_cpu: bool) -> str:
    if show_cpu and comp.cpu_delta is not None:
        return f"{comp.cpu_delta:+.2f}s cpu"
    if comp.secs_delta is not None:
        return f"{comp.secs_delta:+.2f}s"
    return "—"


def _render_change_table(
    rows: Sequence[RepoComparison],
    *,
    show_cpu: bool,
    include_shifts_in_reasons: bool = True,
) -> list[str]:
    time_hdr = "CPU Δ" if show_cpu else "Time Δ"
    lines = [
        f"| Repo | Reasons | Tier | Native | Javac | Differ | Extra | rc | {time_hdr} |",
        "| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- | ---: |",
    ]
    for c in rows:
        reasons: list[str] = []
        reasons.extend(c.regression_reasons)
        reasons.extend(c.improvement_reasons)
        if include_shifts_in_reasons:
            reasons.extend(c.shift_reasons)
        reason_s = ", ".join(reasons) if reasons else "—"
        tier_s = _fmt_tier(c.cand) if c.base.tier == c.cand.tier else f"{_fmt_tier(c.base)} → {_fmt_tier(c.cand)}"
        native_s = f"{c.cand.files_native} ({c.native_delta:+d})" if c.native_delta else str(c.cand.files_native)
        javac_s = f"{c.cand.files_javac} ({c.javac_delta:+d})" if c.javac_delta else str(c.cand.files_javac)
        differ_s = f"{c.cand.differ} ({c.differ_delta:+d})" if c.differ_delta else str(c.cand.differ)
        extra_s = f"{c.cand.extra} ({c.extra_delta:+d})" if c.extra_delta else str(c.cand.extra)
        base_rc_s = _fmt_rc(c.base)
        cand_rc_s = _fmt_rc(c.cand)
        rc_s = cand_rc_s if base_rc_s == cand_rc_s else f"{base_rc_s} → {cand_rc_s}"
        time_s = _fmt_time_delta(c, show_cpu=show_cpu)
        lines.append(
            f"| `{_md_cell(c.repo)}` | {_md_cell(reason_s)} | {_md_cell(tier_s)} "
            f"| {native_s} | {javac_s} | {differ_s} | {extra_s} | {rc_s} | {time_s} |"
        )
    return lines


def _render_single_table(rows: Sequence[RepoResult]) -> list[str]:
    lines = [
        "| Repo | Tier | Native | Javac | Differ | Extra | rc | Identical |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |",
    ]
    for r in rows:
        id_s = "yes" if r.identical else "no"
        lines.append(
            f"| `{_md_cell(r.repo)}` | {_md_cell(_fmt_tier(r))} | {r.files_native} "
            f"| {r.files_javac} | {r.differ} | {r.extra} | {_fmt_rc(r)} | {id_s} |"
        )
    return lines


def render_markdown(diff: RunComparison, *, show_unchanged: bool = False) -> str:
    """Render a RunComparison as a crisp markdown report."""
    b_all, c_all = diff.base_summary, diff.cand_summary
    b_com, c_com = diff.common_base_summary, diff.common_cand_summary
    has_cpu = b_all.cpu_s_total is not None or c_all.cpu_s_total is not None
    has_secs = b_all.secs_total is not None or c_all.secs_total is not None

    lines: list[str] = [
        f"# Corpus Comparison: {_md_cell(diff.base_label)} → {_md_cell(diff.cand_label)}",
        "",
        "## Summary",
        "",
        f"| Metric | {_md_cell(diff.base_label)} | {_md_cell(diff.cand_label)} | Delta (all) | Delta (common) |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ]

    def add_row(label: str, bv: int, cv: int, bc: int, cc: int) -> None:
        lines.append(
            f"| {label} | {bv} | {cv} | {_fmt_signed_int(cv - bv)} | {_fmt_signed_int(cc - bc)} |"
        )

    add_row("Repos", b_all.total_repos, c_all.total_repos, b_com.total_repos, c_com.total_repos)
    add_row("Hottest (all native)", b_all.hottest, c_all.hottest, b_com.hottest, c_com.hottest)
    add_row(
        "Hottest identical",
        b_all.hottest_identical,
        c_all.hottest_identical,
        b_com.hottest_identical,
        c_com.hottest_identical,
    )
    add_row("Mixed (Hottest+javac)", b_all.mixed, c_all.mixed, b_com.mixed, c_com.mixed)
    add_row(
        "Mixed identical",
        b_all.mixed_identical,
        c_all.mixed_identical,
        b_com.mixed_identical,
        c_com.mixed_identical,
    )
    add_row("Normal (all javac)", b_all.normal, c_all.normal, b_com.normal, c_com.normal)
    add_row("Crashes (rc != 0)", b_all.crashes, c_all.crashes, b_com.crashes, c_com.crashes)
    add_row("Files native", b_all.files_native, c_all.files_native, b_com.files_native, c_com.files_native)
    add_row("Files javac", b_all.files_javac, c_all.files_javac, b_com.files_javac, c_com.files_javac)
    lines.append(
        f"| Native share (%) | {b_all.native_pct:.1f}% | {c_all.native_pct:.1f}% "
        f"| {c_all.native_pct - b_all.native_pct:+.1f} pp | {c_com.native_pct - b_com.native_pct:+.1f} pp |"
    )
    add_row(
        "Classes differ",
        b_all.classes_differ,
        c_all.classes_differ,
        b_com.classes_differ,
        c_com.classes_differ,
    )
    add_row(
        "Classes extra",
        b_all.classes_extra,
        c_all.classes_extra,
        b_com.classes_extra,
        c_com.classes_extra,
    )

    if has_secs:
        d_all = (c_all.secs_total - b_all.secs_total) if (b_all.secs_total is not None and c_all.secs_total is not None) else None
        d_com = (c_com.secs_total - b_com.secs_total) if (b_com.secs_total is not None and c_com.secs_total is not None) else None
        lines.append(
            f"| Wall time (s) | {_fmt_opt_float(b_all.secs_total)} | {_fmt_opt_float(c_all.secs_total)} "
            f"| {_fmt_opt_float(d_all, signed=True)} | {_fmt_opt_float(d_com, signed=True)} |"
        )
    if has_cpu:
        d_all = (c_all.cpu_s_total - b_all.cpu_s_total) if (b_all.cpu_s_total is not None and c_all.cpu_s_total is not None) else None
        d_com = (c_com.cpu_s_total - b_com.cpu_s_total) if (b_com.cpu_s_total is not None and c_com.cpu_s_total is not None) else None
        lines.append(
            f"| CPU time (s) | {_fmt_opt_float(b_all.cpu_s_total)} | {_fmt_opt_float(c_all.cpu_s_total)} "
            f"| {_fmt_opt_float(d_all, signed=True)} | {_fmt_opt_float(d_com, signed=True)} |"
        )

    regressions = diff.regressions
    improvements = diff.improvements
    shifts = diff.shifts
    unchanged = diff.unchanged

    lines.extend(["", f"## Regressions ({len(regressions)})", ""])
    if regressions:
        lines.extend(_render_change_table(regressions, show_cpu=has_cpu))
    else:
        lines.append("None.")

    lines.extend(["", f"## Improvements ({len(improvements)})", ""])
    if improvements:
        lines.extend(_render_change_table(improvements, show_cpu=has_cpu))
    else:
        lines.append("None.")

    if shifts:
        lines.extend(["", f"## Tier Flips & Coverage Shifts ({len(shifts)})", ""])
        lines.extend(_render_change_table(shifts, show_cpu=has_cpu))

    if diff.added:
        lines.extend(["", f"## Added Repos ({len(diff.added)})", ""])
        lines.extend(_render_single_table(diff.added))

    if diff.removed:
        lines.extend(["", f"## Removed / Missing Repos ({len(diff.removed)})", ""])
        lines.extend(_render_single_table(diff.removed))

    if show_unchanged and unchanged:
        lines.extend(["", f"## Unchanged Repos ({len(unchanged)})", ""])
        lines.extend(_render_single_table([c.cand for c in unchanged]))
    else:
        lines.extend(["", f"Unchanged: {len(unchanged)} repo(s)."])

    lines.append("")
    if regressions:
        lines.append(
            f"**Result:** FAIL — {len(regressions)} regression(s), "
            f"{len(improvements)} improvement(s), {len(shifts)} tier/coverage shift(s), "
            f"{len(diff.added)} added, {len(diff.removed)} removed."
        )
    else:
        lines.append(
            f"**Result:** PASS — 0 regressions, "
            f"{len(improvements)} improvement(s), {len(shifts)} tier/coverage shift(s), "
            f"{len(diff.added)} added, {len(diff.removed)} removed."
        )

    return "\n".join(lines) + "\n"


def to_json_dict(diff: RunComparison) -> dict[str, Any]:
    """Serialize a RunComparison into a JSON-compatible dictionary."""
    def summary_dict(s: RunSummary) -> dict[str, Any]:
        d = dataclasses.asdict(s)
        d["total_files"] = s.total_files
        d["native_pct"] = round(s.native_pct, 2)
        return d

    def comp_dict(c: RepoComparison) -> dict[str, Any]:
        return {
            "repo": c.repo,
            "status": c.status,
            "base": dataclasses.asdict(c.base),
            "cand": dataclasses.asdict(c.cand),
            "differ_delta": c.differ_delta,
            "extra_delta": c.extra_delta,
            "native_delta": c.native_delta,
            "javac_delta": c.javac_delta,
            "files_delta": c.files_delta,
            "classes_delta": c.classes_delta,
            "secs_delta": c.secs_delta,
            "cpu_delta": c.cpu_delta,
            "tier_flip": c.tier_flip,
            "native_to_javac": c.native_to_javac,
            "javac_to_native": c.javac_to_native,
            "new_crash": c.new_crash,
            "fixed_crash": c.fixed_crash,
            "lost_identical": c.lost_identical,
            "gained_identical": c.gained_identical,
            "regression_reasons": list(c.regression_reasons),
            "improvement_reasons": list(c.improvement_reasons),
            "shift_reasons": list(c.shift_reasons),
        }

    return {
        "base_label": diff.base_label,
        "cand_label": diff.cand_label,
        "has_regressions": diff.has_regressions,
        "base_summary": summary_dict(diff.base_summary),
        "cand_summary": summary_dict(diff.cand_summary),
        "common_base_summary": summary_dict(diff.common_base_summary),
        "common_cand_summary": summary_dict(diff.common_cand_summary),
        "regressions": [comp_dict(c) for c in diff.regressions],
        "improvements": [comp_dict(c) for c in diff.improvements],
        "shifts": [comp_dict(c) for c in diff.shifts],
        "added": [dataclasses.asdict(r) for r in diff.added],
        "removed": [dataclasses.asdict(r) for r in diff.removed],
        "unchanged_repos": [c.repo for c in diff.unchanged],
    }


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("baseline", type=pathlib.Path, help="Baseline corpus run JSON")
    ap.add_argument("candidate", type=pathlib.Path, help="Candidate corpus run JSON")
    ap.add_argument("--base-label", default="", help="Display label for baseline (default: file stem)")
    ap.add_argument("--cand-label", default="", help="Display label for candidate (default: file stem)")
    ap.add_argument("--only", default="", help="Comma-separated list of repo names to compare")
    ap.add_argument("--show-unchanged", action="store_true", help="Include unchanged repos table")
    ap.add_argument("--allow-regress", action="store_true", help="Exit 0 even if regressions are found")
    ap.add_argument("--out", type=pathlib.Path, default=None, help="Write markdown output to file")
    ap.add_argument("--json-out", type=pathlib.Path, default=None, help="Write JSON diff report to file")
    args = ap.parse_args(argv)

    try:
        base = load_run(args.baseline)
        cand = load_run(args.candidate)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"compare_runs.py: {exc}", file=sys.stderr)
        return 2

    base_label = args.base_label or args.baseline.stem
    cand_label = args.cand_label or args.candidate.stem
    only = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else None

    diff = compare_runs(base, cand, base_label=base_label, cand_label=cand_label, only=only)
    md = render_markdown(diff, show_unchanged=args.show_unchanged)

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(md, encoding="utf-8")
    sys.stdout.write(md)

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(to_json_dict(diff), indent=2) + "\n", encoding="utf-8")

    if diff.has_regressions and not args.allow_regress:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
