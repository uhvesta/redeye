#!/usr/bin/env python3
"""Compare javac reference vs redeye .class directories and summarize javap diffs.

Uses only the Python standard library and ``javap -v -p`` (never invokes
``javac`` or ``redeye``).

Examples:
  # Compare <REDEYE_WORK>/corpus/out/<repo>/{ref,rd}
  python3 tools/corpus/diff_report.py jetty

  # Compare explicit directories
  python3 tools/corpus/diff_report.py --ref path/to/ref --rd path/to/rd

  # Emit structured JSON summary
  python3 tools/corpus/diff_report.py jetty --max-classes 20 --json-out diff.json
"""
from __future__ import annotations

import argparse
import collections
import dataclasses
import difflib
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
from typing import Callable, Iterable

META_PREFIX_RE = re.compile(r"^(?:Classfile |  Last modified |  SHA-256 checksum )")
CLASS_DECL_RE = re.compile(
    r"^(?:(?:public|protected|private|abstract|final|static|strictfp|sealed|non-sealed)\s+)*"
    r"(?:class|interface|enum|record|@interface)\s+"
)
MEMBER_DECL_RE = re.compile(r"^  (?!\s)(.+[;)])$")
CLASS_ATTR_RE = re.compile(r"^([A-Za-z][A-Za-z0-9_]*):(?:\s|$)")
SUB_ATTR_RE = re.compile(r"^\s{4,8}([A-Za-z][A-Za-z0-9_]*):(?:\s|$)")
LINE_NUM_ATTRS = frozenset(
    {
        "Code",
        "LineNumberTable",
        "LocalVariableTable",
        "LocalVariableTypeTable",
        "StackMapTable",
        "Exceptions",
        "Signature",
        "MethodParameters",
        "ConstantValue",
        "RuntimeVisibleAnnotations",
        "RuntimeInvisibleAnnotations",
        "RuntimeVisibleTypeAnnotations",
        "RuntimeInvisibleTypeAnnotations",
        "RuntimeVisibleParameterAnnotations",
        "RuntimeInvisibleParameterAnnotations",
        "AnnotationDefault",
        "Deprecated",
        "Synthetic",
    }
)


@dataclasses.dataclass(frozen=True)
class TreeDiff:
    identical: list[str]
    differ: list[str]
    missing: list[str]
    extra: list[str]

    @property
    def is_clean(self) -> bool:
        return not (self.differ or self.missing or self.extra)


@dataclasses.dataclass(frozen=True)
class SectionDiff:
    section: str
    changed_lines: int
    categories: list[str]
    diff_lines: list[str]


@dataclasses.dataclass(frozen=True)
class ClassReport:
    rel_path: str
    ref_size: int
    rd_size: int
    ref_sha1: str
    rd_sha1: str
    sections: list[SectionDiff]
    error: str = ""

    @property
    def total_changed_lines(self) -> int:
        return sum(s.changed_lines for s in self.sections)


def default_out_dir() -> pathlib.Path:
    work = pathlib.Path(os.environ.get("REDEYE_WORK", os.path.expanduser("~/redeye-work")))
    return work / "corpus" / "out"


def resolve_class_dirs(
    repo: str,
    out_dir: pathlib.Path,
    ref_override: str = "",
    rd_override: str = "",
) -> tuple[pathlib.Path, pathlib.Path]:
    if ref_override and rd_override:
        return pathlib.Path(ref_override), pathlib.Path(rd_override)
    if ref_override or rd_override:
        raise ValueError("Provide both --ref and --rd, or omit both and pass a repo name")
    if not repo:
        raise ValueError("Provide a repo name or both --ref and --rd")
    base = out_dir / repo
    return base / "ref", base / "rd"


def find_class_hashes(root: pathlib.Path) -> dict[str, tuple[str, int]]:
    """Map POSIX relative .class paths to (sha1_hex, byte_size)."""
    out: dict[str, tuple[str, int]] = {}
    if not root.is_dir():
        return out
    for dirpath, _dirnames, filenames in os.walk(root):
        for fname in filenames:
            if not fname.endswith(".class"):
                continue
            full = pathlib.Path(dirpath) / fname
            data = full.read_bytes()
            rel = full.relative_to(root).as_posix()
            out[rel] = (hashlib.sha1(data).hexdigest(), len(data))
    return out


def compare_trees(
    ref_dir: pathlib.Path, rd_dir: pathlib.Path
) -> tuple[TreeDiff, dict[str, tuple[str, int]], dict[str, tuple[str, int]]]:
    ref_map = find_class_hashes(ref_dir)
    rd_map = find_class_hashes(rd_dir)
    identical: list[str] = []
    differ: list[str] = []
    missing: list[str] = []
    for rel in sorted(ref_map):
        if rel not in rd_map:
            missing.append(rel)
        elif ref_map[rel][0] == rd_map[rel][0]:
            identical.append(rel)
        else:
            differ.append(rel)
    extra = sorted(rel for rel in rd_map if rel not in ref_map)
    return TreeDiff(identical=identical, differ=differ, missing=missing, extra=extra), ref_map, rd_map


def detect_javap(explicit: str = "") -> str:
    if explicit:
        if pathlib.Path(explicit).is_file():
            return explicit
        found = shutil.which(explicit)
        if found:
            return found
        raise FileNotFoundError(f"javap not found: {explicit}")
    java_home = os.environ.get("JAVA_HOME")
    if java_home:
        cand = pathlib.Path(java_home) / "bin" / "javap"
        if cand.is_file():
            return str(cand)
    found = shutil.which("javap")
    if found:
        return found
    raise FileNotFoundError("Could not locate javap (set JAVA_HOME or pass --javap)")


def run_javap(javap: str, class_file: pathlib.Path, timeout: int = 30) -> str:
    res = subprocess.run(
        [javap, "-v", "-p", str(class_file)],
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    if res.returncode != 0:
        msg = (res.stderr or res.stdout).strip().splitlines()
        detail = msg[-1] if msg else f"exit code {res.returncode}"
        raise RuntimeError(f"javap failed on {class_file.name}: {detail}")
    return res.stdout


def normalize_javap_lines(text: str, strip_meta: bool = True) -> list[str]:
    lines = text.splitlines()
    if not strip_meta:
        return lines
    out: list[str] = []
    in_preamble = True
    for line in lines:
        if in_preamble and META_PREFIX_RE.match(line):
            continue
        if in_preamble and line.strip() and not line.startswith(" "):
            in_preamble = False
        out.append(line)
    return out


def split_javap_sections(text: str, strip_meta: bool = True) -> dict[str, list[str]]:
    """Split ``javap -v -p`` output into ordered logical sections."""
    lines = normalize_javap_lines(text, strip_meta=strip_meta)
    sections: dict[str, list[str]] = {}

    def add(name: str, line: str) -> None:
        sections.setdefault(name, []).append(line)

    state = "header"
    current = "header"
    in_class_body = False
    after_body = False

    for line in lines:
        stripped = line.strip()
        if not in_class_body and not after_body:
            if line == "Constant pool:":
                state = "cp"
                current = "constant_pool"
                add(current, line)
                continue
            if state == "cp":
                if stripped and not line.startswith(" "):
                    state = "header"
                    current = "header"
                else:
                    add(current, line)
                    continue
            if CLASS_DECL_RE.match(line):
                current = "header"
                add(current, line)
                if line.rstrip().endswith("{"):
                    in_class_body = True
                continue
            if stripped == "{":
                add("header", line)
                in_class_body = True
                continue
            add("header", line)
            continue

        if in_class_body:
            if line == "}":
                add("header", line)
                in_class_body = False
                after_body = True
                current = "attr:footer"
                continue
            m = MEMBER_DECL_RE.match(line)
            if m:
                sig = m.group(1).strip()
                current = f"member:{sig}"
                add(current, line)
                continue
            if not current.startswith("member:"):
                current = "header"
            add(current, line)
            continue

        # After closing brace: class-level attributes (SourceFile, InnerClasses, ...)
        m_attr = CLASS_ATTR_RE.match(line)
        if m_attr:
            current = f"attr:{m_attr.group(1)}"
        elif current == "attr:footer" and stripped == "":
            continue
        add(current, line)

    return sections


def _active_sub_attrs(lines: list[str]) -> list[str]:
    """Track the enclosing member attribute for each line of a member section."""
    active: list[str] = []
    cur_attr = ""
    for line in lines:
        m = SUB_ATTR_RE.match(line)
        if m and m.group(1) in LINE_NUM_ATTRS:
            cur_attr = m.group(1)
        elif line.startswith("    descriptor:"):
            cur_attr = "descriptor"
        elif line.startswith("    flags:"):
            cur_attr = "flags"
        elif MEMBER_DECL_RE.match(line):
            cur_attr = "declaration"
        active.append(cur_attr)
    return active


def detect_member_categories(ref_lines: list[str], rd_lines: list[str]) -> list[str]:
    """Identify which member attributes changed between two versions of a member."""
    ref_attrs = _active_sub_attrs(ref_lines)
    rd_attrs = _active_sub_attrs(rd_lines)
    sm = difflib.SequenceMatcher(a=ref_lines, b=rd_lines, autojunk=False)
    cats: set[str] = set()
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        for idx in range(i1, i2):
            if ref_attrs[idx]:
                cats.add(ref_attrs[idx])
        for idx in range(j1, j2):
            if rd_attrs[idx]:
                cats.add(rd_attrs[idx])
    return sorted(cats) if cats else ["member"]


def section_category(section_name: str, categories: list[str]) -> list[str]:
    if section_name == "constant_pool":
        return ["constant_pool"]
    if section_name == "header":
        return ["header"]
    if section_name.startswith("attr:"):
        return [section_name[len("attr:") :]]
    if section_name.startswith("member:"):
        return categories or ["member"]
    return [section_name]


def diff_javap_outputs(
    ref_text: str,
    rd_text: str,
    context: int = 2,
    max_diff_lines: int = 24,
    strip_meta: bool = True,
) -> list[SectionDiff]:
    ref_sec = split_javap_sections(ref_text, strip_meta=strip_meta)
    rd_sec = split_javap_sections(rd_text, strip_meta=strip_meta)
    all_keys = list(dict.fromkeys([*ref_sec.keys(), *rd_sec.keys()]))
    diffs: list[SectionDiff] = []
    for key in all_keys:
        a = ref_sec.get(key, [])
        b = rd_sec.get(key, [])
        if a == b:
            continue
        raw_diff = list(
            difflib.unified_diff(a, b, fromfile="ref", tofile="rd", lineterm="", n=context)
        )
        changed = sum(
            1
            for ln in raw_diff
            if (ln.startswith("+") or ln.startswith("-"))
            and not ln.startswith("+++")
            and not ln.startswith("---")
        )
        if key.startswith("member:"):
            cats = detect_member_categories(a, b)
        else:
            cats = section_category(key, [])
        snippet = raw_diff[:max_diff_lines] if max_diff_lines > 0 else []
        if max_diff_lines > 0 and len(raw_diff) > max_diff_lines:
            snippet.append(f"... ({len(raw_diff) - max_diff_lines} more diff lines truncated)")
        diffs.append(
            SectionDiff(
                section=key,
                changed_lines=changed,
                categories=cats,
                diff_lines=snippet,
            )
        )
    diffs.sort(key=lambda s: (-s.changed_lines, s.section))
    return diffs


def aggregate_categories(reports: Iterable[ClassReport]) -> list[tuple[str, int, int]]:
    """Aggregate (category, class_count, total_changed_lines) across reports."""
    cls_counts: collections.Counter[str] = collections.Counter()
    line_counts: collections.Counter[str] = collections.Counter()
    for rep in reports:
        seen_in_class: set[str] = set()
        for sec in rep.sections:
            for cat in sec.categories:
                line_counts[cat] += sec.changed_lines
                if cat not in seen_in_class:
                    seen_in_class.add(cat)
                    cls_counts[cat] += 1
    rows = [(cat, cls_counts[cat], line_counts[cat]) for cat in cls_counts]
    rows.sort(key=lambda r: (-r[1], -r[2], r[0]))
    return rows


def build_reports(
    ref_dir: pathlib.Path,
    rd_dir: pathlib.Path,
    differ: list[str],
    ref_map: dict[str, tuple[str, int]],
    rd_map: dict[str, tuple[str, int]],
    javap_fn: Callable[[pathlib.Path], str],
    max_classes: int = 10,
    context: int = 2,
    max_diff_lines: int = 24,
    strip_meta: bool = True,
) -> list[ClassReport]:
    selected = differ if max_classes <= 0 else differ[:max_classes]
    reports: list[ClassReport] = []
    for rel in selected:
        ref_sha1, ref_size = ref_map[rel]
        rd_sha1, rd_size = rd_map[rel]
        try:
            ref_text = javap_fn(ref_dir / rel)
            rd_text = javap_fn(rd_dir / rel)
            sections = diff_javap_outputs(
                ref_text,
                rd_text,
                context=context,
                max_diff_lines=max_diff_lines,
                strip_meta=strip_meta,
            )
            reports.append(
                ClassReport(
                    rel_path=rel,
                    ref_size=ref_size,
                    rd_size=rd_size,
                    ref_sha1=ref_sha1,
                    rd_sha1=rd_sha1,
                    sections=sections,
                )
            )
        except Exception as exc:
            reports.append(
                ClassReport(
                    rel_path=rel,
                    ref_size=ref_size,
                    rd_size=rd_size,
                    ref_sha1=ref_sha1,
                    rd_sha1=rd_sha1,
                    sections=[],
                    error=str(exc),
                )
            )
    return reports


def format_report(
    label: str,
    tree: TreeDiff,
    reports: list[ClassReport],
    top: int = 10,
) -> str:
    out: list[str] = []
    out.append(f"=== Diff Report: {label} ===")
    out.append(
        f"classes: identical={len(tree.identical)} differ={len(tree.differ)} "
        f"missing={len(tree.missing)} extra={len(tree.extra)}"
    )
    if tree.missing:
        shown = ", ".join(tree.missing[:top])
        suffix = f" (+{len(tree.missing) - top} more)" if len(tree.missing) > top else ""
        out.append(f"missing: {shown}{suffix}")
    if tree.extra:
        shown = ", ".join(tree.extra[:top])
        suffix = f" (+{len(tree.extra) - top} more)" if len(tree.extra) > top else ""
        out.append(f"extra:   {shown}{suffix}")

    if not reports:
        return "\n".join(out)

    agg = aggregate_categories(reports)
    if agg:
        out.append("\nTop differing sections (across inspected classes):")
        for cat, cls_n, line_n in agg[:top]:
            out.append(f"  {cat:32} classes={cls_n:4} changed_lines={line_n:6}")

    out.append(f"\nInspected classes ({len(reports)}/{len(tree.differ)} differing):")
    for rep in reports:
        out.append(
            f"\n--- {rep.rel_path} (ref={rep.ref_size}B rd={rep.rd_size}B "
            f"changed_lines={rep.total_changed_lines}) ---"
        )
        if rep.error:
            out.append(f"  ERROR: {rep.error}")
            continue
        if not rep.sections:
            out.append("  (bytes differ, but normalized javap -v -p output matched)")
            continue
        for sec in rep.sections[:top]:
            cats = ",".join(sec.categories)
            out.append(f"  [{sec.section}] changed={sec.changed_lines} ({cats})")
            for dline in sec.diff_lines:
                out.append(f"    {dline}")
        if len(rep.sections) > top:
            out.append(f"  ... ({len(rep.sections) - top} more differing sections)")
    return "\n".join(out)


def to_json_dict(label: str, tree: TreeDiff, reports: list[ClassReport], top: int = 10) -> dict:
    return {
        "label": label,
        "summary": {
            "identical": len(tree.identical),
            "differ": len(tree.differ),
            "missing": len(tree.missing),
            "extra": len(tree.extra),
        },
        "missing": tree.missing,
        "extra": tree.extra,
        "top_sections": [
            {"category": cat, "classes": cls_n, "changed_lines": line_n}
            for cat, cls_n, line_n in aggregate_categories(reports)[:top]
        ],
        "classes": [dataclasses.asdict(rep) for rep in reports],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("repo", nargs="?", default="", help="Repo name under --out-dir")
    ap.add_argument(
        "--out-dir",
        type=pathlib.Path,
        default=None,
        help="Corpus output root (default: $REDEYE_WORK/corpus/out or ~/redeye-work/corpus/out)",
    )
    ap.add_argument("--ref", default="", help="Explicit ref class directory override")
    ap.add_argument("--rd", default="", help="Explicit rd class directory override")
    ap.add_argument("--javap", default="", help="Path to javap executable")
    ap.add_argument(
        "--max-classes",
        type=int,
        default=10,
        help="Maximum differing classes to run javap on (0 = all, default: 10)",
    )
    ap.add_argument(
        "--top",
        type=int,
        default=10,
        help="Maximum top sections to display (default: 10)",
    )
    ap.add_argument(
        "--context",
        type=int,
        default=2,
        help="Unified diff context lines (default: 2)",
    )
    ap.add_argument(
        "--max-diff-lines",
        type=int,
        default=24,
        help="Maximum unified diff lines printed per section (0 = summary only, default: 24)",
    )
    ap.add_argument(
        "--only",
        default="",
        help="Filter differing .class paths by substring",
    )
    ap.add_argument(
        "--keep-meta",
        action="store_true",
        help="Keep Classfile/Last modified/SHA-256 preamble lines in diff",
    )
    ap.add_argument(
        "--json-out",
        default="",
        help="Optional path to write JSON report",
    )
    args = ap.parse_args(argv)

    out_dir = args.out_dir if args.out_dir is not None else default_out_dir()
    try:
        ref_dir, rd_dir = resolve_class_dirs(args.repo, out_dir, args.ref, args.rd)
    except ValueError as exc:
        print(f"diff_report.py: {exc}", file=sys.stderr)
        return 2

    if not ref_dir.is_dir() or not rd_dir.is_dir():
        print(
            f"diff_report.py: missing class dir(s): ref={ref_dir} ({ref_dir.is_dir()}), "
            f"rd={rd_dir} ({rd_dir.is_dir()})",
            file=sys.stderr,
        )
        return 2

    label = args.repo or f"{ref_dir.name} vs {rd_dir.name}"
    tree, ref_map, rd_map = compare_trees(ref_dir, rd_dir)
    differ = tree.differ
    if args.only:
        differ = [p for p in differ if args.only in p]

    reports: list[ClassReport] = []
    if differ:
        try:
            javap_bin = detect_javap(args.javap)
        except FileNotFoundError as exc:
            print(f"diff_report.py: {exc}", file=sys.stderr)
            return 2
        reports = build_reports(
            ref_dir=ref_dir,
            rd_dir=rd_dir,
            differ=differ,
            ref_map=ref_map,
            rd_map=rd_map,
            javap_fn=lambda p: run_javap(javap_bin, p),
            max_classes=args.max_classes,
            context=args.context,
            max_diff_lines=args.max_diff_lines,
            strip_meta=not args.keep_meta,
        )

    print(format_report(label, tree, reports, top=args.top))
    if args.json_out:
        pathlib.Path(args.json_out).write_text(
            json.dumps(to_json_dict(label, tree, reports, top=args.top), indent=2) + "\n",
            encoding="utf-8",
        )
    return 0 if tree.is_clean else 1


if __name__ == "__main__":
    sys.exit(main())
