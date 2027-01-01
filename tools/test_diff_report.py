#!/usr/bin/env python3
"""Unit tests for tools/corpus/diff_report.py (never invokes javac or redeye)."""
from __future__ import annotations

import importlib.util
import io
import json
import os
import pathlib
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
DIFF_REPORT_PATH = REPO_ROOT / "tools" / "corpus" / "diff_report.py"


def load_diff_report():
    spec = importlib.util.spec_from_file_location("diff_report", DIFF_REPORT_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


dr = load_diff_report()

SAMPLE_REF_JAVAP = """\
Classfile /tmp/a/ref/pkg/Demo.class
  Last modified Jan 1, 2027; size 412 bytes
  SHA-256 checksum aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
  Compiled from "Demo.java"
public class pkg.Demo
  minor version: 0
  major version: 61
  flags: (0x0021) ACC_PUBLIC, ACC_SUPER
  this_class: #7                          // pkg/Demo
  super_class: #2                         // java/lang/Object
  interfaces: 0, fields: 0, methods: 2, attributes: 1
Constant pool:
   #1 = Methodref          #2.#3          // java/lang/Object."<init>":()V
   #2 = Class              #4             // java/lang/Object
   #3 = NameAndType        #5:#6          // "<init>":()V
   #4 = Utf8               java/lang/Object
   #5 = Utf8               <init>
   #6 = Utf8               ()V
   #7 = Class              #8             // pkg/Demo
   #8 = Utf8               pkg/Demo
   #9 = Utf8               val
  #10 = Utf8               ()I
  #11 = Utf8               Code
  #12 = Utf8               LineNumberTable
  #13 = Utf8               SourceFile
  #14 = Utf8               Demo.java
{
  public pkg.Demo();
    descriptor: ()V
    flags: (0x0001) ACC_PUBLIC
    Code:
      stack=1, locals=1, args_size=1
         0: aload_0
         1: invokespecial #1                  // Method java/lang/Object."<init>":()V
         4: return
      LineNumberTable:
        line 3: 0

  public int val();
    descriptor: ()I
    flags: (0x0001) ACC_PUBLIC
    Code:
      stack=1, locals=1, args_size=1
         0: iconst_1
         1: ireturn
      LineNumberTable:
        line 5: 0
}
SourceFile: "Demo.java"
"""

SAMPLE_RD_JAVAP = """\
Classfile /tmp/b/rd/pkg/Demo.class
  Last modified Jan 1, 2027; size 415 bytes
  SHA-256 checksum bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb
  Compiled from "Demo.java"
public class pkg.Demo
  minor version: 0
  major version: 61
  flags: (0x0021) ACC_PUBLIC, ACC_SUPER
  this_class: #7                          // pkg/Demo
  super_class: #2                         // java/lang/Object
  interfaces: 0, fields: 0, methods: 2, attributes: 1
Constant pool:
   #1 = Methodref          #2.#3          // java/lang/Object."<init>":()V
   #2 = Class              #4             // java/lang/Object
   #3 = NameAndType        #5:#6          // "<init>":()V
   #4 = Utf8               java/lang/Object
   #5 = Utf8               <init>
   #6 = Utf8               ()V
   #7 = Class              #8             // pkg/Demo
   #8 = Utf8               pkg/Demo
   #9 = Utf8               val
  #10 = Utf8               ()I
  #11 = Utf8               Code
  #12 = Utf8               LineNumberTable
  #13 = Utf8               SourceFile
  #14 = Utf8               Other.java
{
  public pkg.Demo();
    descriptor: ()V
    flags: (0x0001) ACC_PUBLIC
    Code:
      stack=1, locals=1, args_size=1
         0: aload_0
         1: invokespecial #1                  // Method java/lang/Object."<init>":()V
         4: return
      LineNumberTable:
        line 3: 0

  public int val();
    descriptor: ()I
    flags: (0x0001) ACC_PUBLIC
    Code:
      stack=1, locals=1, args_size=1
         0: iconst_2
         1: ireturn
      LineNumberTable:
        line 6: 0
}
SourceFile: "Other.java"
"""


class DiffReportTest(unittest.TestCase):
    def test_resolve_class_dirs(self):
        out = pathlib.Path("/tmp/corpus/out")
        ref, rd = dr.resolve_class_dirs("demo", out)
        self.assertEqual(ref, out / "demo" / "ref")
        self.assertEqual(rd, out / "demo" / "rd")

        ref2, rd2 = dr.resolve_class_dirs("", out, "/x/ref", "/y/rd")
        self.assertEqual(ref2, pathlib.Path("/x/ref"))
        self.assertEqual(rd2, pathlib.Path("/y/rd"))

        with self.assertRaises(ValueError):
            dr.resolve_class_dirs("demo", out, ref_override="/x/ref")
        with self.assertRaises(ValueError):
            dr.resolve_class_dirs("", out)

    def test_compare_trees(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            ref = root / "ref"
            rd = root / "rd"
            for rel, content in [
                ("pkg/Same.class", b"same"),
                ("pkg/Diff.class", b"ref-bytes"),
                ("pkg/OnlyRef.class", b"only-ref"),
                ("pkg/Ignore.txt", b"not-a-class"),
            ]:
                p = ref / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(content)
            for rel, content in [
                ("pkg/Same.class", b"same"),
                ("pkg/Diff.class", b"rd-bytes-longer"),
                ("pkg/OnlyRd.class", b"only-rd"),
            ]:
                p = rd / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(content)

            tree, ref_map, rd_map = dr.compare_trees(ref, rd)
            self.assertEqual(tree.identical, ["pkg/Same.class"])
            self.assertEqual(tree.differ, ["pkg/Diff.class"])
            self.assertEqual(tree.missing, ["pkg/OnlyRef.class"])
            self.assertEqual(tree.extra, ["pkg/OnlyRd.class"])
            self.assertFalse(tree.is_clean)
            self.assertEqual(ref_map["pkg/Diff.class"][1], len(b"ref-bytes"))
            self.assertEqual(rd_map["pkg/Diff.class"][1], len(b"rd-bytes-longer"))

    def test_normalize_javap_lines(self):
        stripped = dr.normalize_javap_lines(SAMPLE_REF_JAVAP, strip_meta=True)
        self.assertFalse(any(line.startswith("Classfile ") for line in stripped))
        self.assertFalse(any("Last modified " in line for line in stripped))
        self.assertFalse(any("SHA-256 checksum " in line for line in stripped))
        self.assertTrue(any('Compiled from "Demo.java"' in line for line in stripped))

        kept = dr.normalize_javap_lines(SAMPLE_REF_JAVAP, strip_meta=False)
        self.assertTrue(any(line.startswith("Classfile ") for line in kept))

    def test_split_and_diff_javap_outputs(self):
        secs = dr.split_javap_sections(SAMPLE_REF_JAVAP)
        self.assertIn("header", secs)
        self.assertIn("constant_pool", secs)
        self.assertIn("member:public pkg.Demo();", secs)
        self.assertIn("member:public int val();", secs)
        self.assertIn("attr:SourceFile", secs)

        diffs = dr.diff_javap_outputs(SAMPLE_REF_JAVAP, SAMPLE_RD_JAVAP, context=1, max_diff_lines=10)
        by_sec = {d.section: d for d in diffs}
        self.assertNotIn("header", by_sec)
        self.assertNotIn("member:public pkg.Demo();", by_sec)
        self.assertIn("constant_pool", by_sec)
        self.assertIn("member:public int val();", by_sec)
        self.assertIn("attr:SourceFile", by_sec)

        val_diff = by_sec["member:public int val();"]
        self.assertEqual(val_diff.changed_lines, 4)
        self.assertEqual(val_diff.categories, ["Code", "LineNumberTable"])
        self.assertEqual(diffs[0].section, "member:public int val();")

    def test_diff_truncation_and_zero_lines(self):
        no_snippet = dr.diff_javap_outputs(SAMPLE_REF_JAVAP, SAMPLE_RD_JAVAP, max_diff_lines=0)
        self.assertTrue(all(d.diff_lines == [] for d in no_snippet))

        tiny = dr.diff_javap_outputs(SAMPLE_REF_JAVAP, SAMPLE_RD_JAVAP, max_diff_lines=3)
        val_diff = next(d for d in tiny if d.section == "member:public int val();")
        self.assertTrue(any("truncated" in ln for ln in val_diff.diff_lines))

    def test_build_reports_and_aggregate(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            ref = root / "ref"
            rd = root / "rd"
            (ref / "pkg").mkdir(parents=True)
            (rd / "pkg").mkdir(parents=True)
            (ref / "pkg" / "Demo.class").write_bytes(b"111")
            (rd / "pkg" / "Demo.class").write_bytes(b"2222")
            (ref / "pkg" / "Err.class").write_bytes(b"aaa")
            (rd / "pkg" / "Err.class").write_bytes(b"bbb")

            tree, ref_map, rd_map = dr.compare_trees(ref, rd)

            def fake_javap(path: pathlib.Path) -> str:
                if path.name == "Err.class":
                    raise RuntimeError("boom")
                return SAMPLE_REF_JAVAP if "ref" in path.parts else SAMPLE_RD_JAVAP

            reports = dr.build_reports(ref, rd, tree.differ, ref_map, rd_map, fake_javap, max_classes=10)
            self.assertEqual(len(reports), 2)
            self.assertEqual(reports[1].error, "boom")

            agg = dr.aggregate_categories(reports)
            cats = {c: (cls_n, lines) for c, cls_n, lines in agg}
            self.assertEqual(cats["Code"], (1, 4))
            self.assertEqual(cats["LineNumberTable"], (1, 4))
            self.assertEqual(cats["constant_pool"], (1, 2))
            self.assertEqual(cats["SourceFile"], (1, 2))

            text = dr.format_report("demo", tree, reports, top=5)
            self.assertIn("classes: identical=0 differ=2 missing=0 extra=0", text)
            self.assertIn("ERROR: boom", text)
            self.assertIn("member:public int val();", text)

            payload = dr.to_json_dict("demo", tree, reports, top=5)
            self.assertEqual(payload["summary"]["differ"], 2)
            self.assertEqual(payload["classes"][0]["rel_path"], "pkg/Demo.class")

    def test_detect_javap(self):
        with tempfile.TemporaryDirectory() as td:
            fake_bin = pathlib.Path(td) / "bin" / "javap"
            fake_bin.parent.mkdir(parents=True)
            fake_bin.write_text("#!/bin/sh\n")
            self.assertEqual(dr.detect_javap(str(fake_bin)), str(fake_bin))
            with mock.patch.dict(os.environ, {"JAVA_HOME": td}, clear=False):
                self.assertEqual(dr.detect_javap(), str(fake_bin))
            with self.assertRaises(FileNotFoundError):
                dr.detect_javap("/nonexistent/path/to/javap")

    def test_main_clean_and_diff_and_missing(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            ref = root / "demo" / "ref"
            rd = root / "demo" / "rd"
            (ref / "pkg").mkdir(parents=True)
            (rd / "pkg").mkdir(parents=True)
            (ref / "pkg" / "Demo.class").write_bytes(b"same")
            (rd / "pkg" / "Demo.class").write_bytes(b"same")

            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = dr.main(["demo", "--out-dir", str(root)])
            self.assertEqual(rc, 0)
            self.assertIn("identical=1 differ=0", out_buf.getvalue())

            (rd / "pkg" / "Demo.class").write_bytes(b"changed")
            fake_javap = root / "fake-javap"
            fake_javap.write_text("#!/bin/sh\n")
            json_out = root / "out.json"

            def fake_run(cmd, capture_output=True, text=True, timeout=30, check=False):
                assert cmd[0] == str(fake_javap)
                assert cmd[1:3] == ["-v", "-p"]
                content = SAMPLE_REF_JAVAP if "/ref/" in cmd[3] else SAMPLE_RD_JAVAP
                return mock.Mock(returncode=0, stdout=content, stderr="")

            out_buf = io.StringIO()
            with mock.patch.object(dr.subprocess, "run", side_effect=fake_run):
                with redirect_stdout(out_buf):
                    rc = dr.main(
                        [
                            "demo",
                            "--out-dir",
                            str(root),
                            "--javap",
                            str(fake_javap),
                            "--json-out",
                            str(json_out),
                        ]
                    )
            self.assertEqual(rc, 1)
            self.assertIn("differ=1", out_buf.getvalue())
            data = json.loads(json_out.read_text(encoding="utf-8"))
            self.assertEqual(data["summary"]["differ"], 1)

            err_buf = io.StringIO()
            with redirect_stderr(err_buf):
                rc_missing = dr.main(["missing-repo", "--out-dir", str(root)])
            self.assertEqual(rc_missing, 2)


if __name__ == "__main__":
    unittest.main()
