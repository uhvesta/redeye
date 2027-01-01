#!/usr/bin/env python3
"""Unit tests for JDK version parsing and write_cp_argfile quoting (never invokes javac or redeye)."""
from __future__ import annotations

import importlib.util
import pathlib
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


def _load(name: str, rel_path: str):
    path = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


corpus = _load("redeye_test_corpus", "tools/corpus/corpus.py")
oss_junit_test = _load("redeye_test_oss_junit_test", "tools/oss_junit_test.py")
flags_test = _load("redeye_test_flags_test", "tools/flags_test.py")
build_dropin = _load("redeye_test_build_dropin", "tools/harness/build_dropin.py")
ap_parity = _load("redeye_test_ap_parity", "tools/harness/ap_parity.py")


class JdkVersionParsingTests(unittest.TestCase):
    VERSION_CASES = [
        ('JAVA_VERSION="1.8.0_402"\n', 8),
        ('JAVA_VERSION="1.7.0_80"\n', 7),
        ('JAVA_VERSION="17.0.21.1"\n', 17),
        ('JAVA_VERSION="21.0.13.0.3"\n', 21),
        ('JAVA_VERSION="24-ea"\n', 24),
        ('JAVA_VERSION="25"\n', 25),
        ('IMPLEMENTOR="test"\nJAVA_VERSION="1.8.0_392"\n', 8),
        ('OTHER_JAVA_VERSION="99"\n', None),
        ('JAVA_VERSION="unknown"\n', None),
        ("", None),
    ]

    def test_jdk_major_helpers(self) -> None:
        helpers = [
            ("oss_junit_test", oss_junit_test._jdk_major),
            ("build_dropin", build_dropin._jdk_major),
            ("ap_parity", ap_parity._jdk_major),
        ]
        with tempfile.TemporaryDirectory() as td:
            jdk = pathlib.Path(td)
            for label, fn in helpers:
                with self.subTest(helper=label, case="missing_release"):
                    self.assertIsNone(fn(jdk / "absent"))
            rel = jdk / "release"
            for content, expected in self.VERSION_CASES:
                rel.write_text(content, encoding="utf-8")
                for label, fn in helpers:
                    with self.subTest(helper=label, content=content):
                        self.assertEqual(fn(jdk), expected)

    def test_flags_version_of(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            jdk = pathlib.Path(td)
            rel = jdk / "release"
            for content, expected in self.VERSION_CASES:
                rel.write_text(content, encoding="utf-8")
                with self.subTest(content=content):
                    self.assertEqual(flags_test.version_of(str(jdk)), expected)


class WriteCpArgfileTests(unittest.TestCase):
    def test_plain_and_trailing_newline(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            arg = pathlib.Path(td) / "sub" / "cp.arg"
            ret = corpus.write_cp_argfile(arg, "/a/b.jar:/c/d.jar\n")
            self.assertEqual(ret, arg)
            self.assertEqual(arg.read_text(encoding="utf-8"), "-cp\n/a/b.jar:/c/d.jar\n")

    def test_quoting_special_characters(self) -> None:
        cases = [
            ("/a/my lib/b.jar:/c/d.jar", '-cp\n"/a/my lib/b.jar:/c/d.jar"\n'),
            ("/a/t\tb/c.jar", '-cp\n"/a/t\tb/c.jar"\n'),
            ("/a/it's/b.jar", '-cp\n"/a/it\'s/b.jar"\n'),
            (r'/a/b"c.jar', '-cp\n"' + r'/a/b\"c.jar' + '"\n'),
            (r"/a/b\c.jar", '-cp\n"' + r"/a/b\\c.jar" + '"\n'),
            (r'/a/\"b.jar', '-cp\n"' + r'/a/\\\"b.jar' + '"\n'),
            ("/a/#gen/b.jar", '-cp\n"/a/#gen/b.jar"\n'),
            ("@lib/a.jar", '-cp\n"@lib/a.jar"\n'),
        ]
        with tempfile.TemporaryDirectory() as td:
            arg = pathlib.Path(td) / "cp.arg"
            for cp, expected in cases:
                with self.subTest(cp=cp):
                    corpus.write_cp_argfile(arg, cp)
                    self.assertEqual(arg.read_text(encoding="utf-8"), expected)

    def test_empty_classpath(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            arg = root / "cp.arg"
            for raw in ("", "   \r\n  "):
                with self.subTest(raw=raw, empty_dir=None):
                    corpus.write_cp_argfile(arg, raw)
                    self.assertEqual(arg.read_text(encoding="utf-8"), '-cp\n""\n')

            plain_empty = pathlib.Path("/opt/empty")
            corpus.write_cp_argfile(arg, "", empty_dir=plain_empty)
            self.assertEqual(arg.read_text(encoding="utf-8"), "-cp\n/opt/empty\n")

            spaced_empty = pathlib.Path("/opt/empty dir")
            corpus.write_cp_argfile(arg, "  \n", empty_dir=spaced_empty)
            self.assertEqual(arg.read_text(encoding="utf-8"), '-cp\n"/opt/empty dir"\n')


if __name__ == "__main__":
    unittest.main()
