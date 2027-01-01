#!/usr/bin/env python3
"""Offline unit tests for corpus.py --javac-xmx and detect_java_home(min_release=...).

Never invokes javac, redeye, or the network.
"""
from __future__ import annotations

import importlib.util
import io
import os
import pathlib
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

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


corpus = _load("redeye_test_corpus_val3_flags", "tools/corpus/corpus.py")


def _make_fake_jdk(root: pathlib.Path, name: str, java_version: str) -> pathlib.Path:
    jdk = root / name
    (jdk / "bin").mkdir(parents=True, exist_ok=True)
    (jdk / "bin" / "javac").write_text("#!/bin/sh\n", encoding="utf-8")
    (jdk / "release").write_text(f'JAVA_VERSION="{java_version}"\n', encoding="utf-8")
    return jdk


class DetectJavaHomeTests(unittest.TestCase):
    def setUp(self) -> None:
        self._td = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._td.name)
        self.jdk17 = _make_fake_jdk(self.tmp, "jdk-17", "17.0.14")
        self.jdk21 = _make_fake_jdk(self.tmp, "jdk-21", "21.0.6")
        self.jdk24 = _make_fake_jdk(self.tmp, "jdk-24", "24.0.1")
        self.jdk25 = _make_fake_jdk(self.tmp, "jdk-25", "25")
        self.jdk26 = _make_fake_jdk(self.tmp, "jdk-26", "26-ea")

    def tearDown(self) -> None:
        self._td.cleanup()

    def _detect(
        self,
        jdks: list[pathlib.Path],
        *,
        min_release: int | None = None,
        java_home_env: str | None = None,
    ) -> pathlib.Path:
        env = {} if java_home_env is None else {"JAVA_HOME": java_home_env}

        def _fake_glob(pattern: str) -> list[str]:
            if pattern.endswith("/.local-jdks/*"):
                return [str(p) for p in jdks]
            return []

        with (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.object(corpus.glob, "glob", side_effect=_fake_glob),
            mock.patch.object(corpus.shutil, "which", return_value=None),
        ):
            if min_release is None:
                return corpus.detect_java_home()
            return corpus.detect_java_home(min_release=min_release)

    def test_java_home_env_takes_precedence_when_meeting_min_release(self) -> None:
        self.assertEqual(
            self._detect([self.jdk24, self.jdk25], min_release=0, java_home_env=str(self.jdk17)),
            self.jdk17,
        )
        self.assertEqual(
            self._detect([self.jdk24, self.jdk25], min_release=17, java_home_env=str(self.jdk17)),
            self.jdk17,
        )
        self.assertEqual(
            self._detect([self.jdk24, self.jdk25, self.jdk26], min_release=25, java_home_env=str(self.jdk25)),
            self.jdk25,
        )

    def test_java_home_older_than_min_release_exits_2(self) -> None:
        jdk8 = _make_fake_jdk(self.tmp, "jdk-8", "1.8.0_402")
        for jdk, ver, min_rel in (
            (self.jdk21, 21, 25),
            (self.jdk17, 17, 25),
            (jdk8, 8, 17),
        ):
            with self.subTest(jdk=jdk.name, ver=ver, min_release=min_rel):
                err = io.StringIO()
                with redirect_stderr(err), self.assertRaises(SystemExit) as ctx:
                    self._detect([self.jdk24, self.jdk25], min_release=min_rel, java_home_env=str(jdk))
                self.assertEqual(ctx.exception.code, 2)
                msg = err.getvalue()
                self.assertIn("JAVA_HOME", msg)
                self.assertIn(str(jdk), msg)
                self.assertIn(f"JDK {ver}", msg)
                self.assertIn(str(min_rel), msg)

    def test_java_home_without_release_file_is_allowed(self) -> None:
        jdk_norel = self.tmp / "jdk-norel"
        (jdk_norel / "bin").mkdir(parents=True)
        (jdk_norel / "bin" / "javac").write_text("#!/bin/sh\n", encoding="utf-8")
        got = self._detect([self.jdk24, self.jdk25], min_release=25, java_home_env=str(jdk_norel))
        self.assertEqual(got, jdk_norel)

    def test_default_and_le_24_keep_jdk24_preference(self) -> None:
        jdks = [self.jdk17, self.jdk24, self.jdk25]
        self.assertEqual(self._detect(jdks), self.jdk24)
        self.assertEqual(self._detect(jdks, min_release=0), self.jdk24)
        self.assertEqual(self._detect(jdks, min_release=17), self.jdk24)
        self.assertEqual(self._detect(jdks, min_release=21), self.jdk24)
        self.assertEqual(self._detect(jdks, min_release=24), self.jdk24)

    def test_min_release_25_selects_jdk25_over_jdk24(self) -> None:
        jdks = [self.jdk17, self.jdk21, self.jdk24, self.jdk25]
        self.assertEqual(self._detect(jdks, min_release=25), self.jdk25)

    def test_min_release_25_picks_highest_eligible_jdk(self) -> None:
        jdks = [self.jdk24, self.jdk25, self.jdk26]
        self.assertEqual(self._detect(jdks, min_release=25), self.jdk26)

    def test_min_release_unmet_falls_back_to_highest_installed(self) -> None:
        jdks = [self.jdk17, self.jdk21]
        self.assertEqual(self._detect(jdks, min_release=25), self.jdk21)

    def test_no_jdk24_default_picks_highest_installed(self) -> None:
        jdks = [self.jdk17, self.jdk21, self.jdk25]
        self.assertEqual(self._detect(jdks), self.jdk25)


class JavacXmxTests(unittest.TestCase):
    def setUp(self) -> None:
        self._td = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._td.name)
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        (self.repo / "A.java").write_text("class A {}\n", encoding="utf-8")
        self.out_dir = self.tmp / "out"
        self.empty_dir = self.tmp / "empty"
        self.jdk = self.tmp / "jdk"

    def tearDown(self) -> None:
        self._td.cleanup()

    def _run_make_ref(self, **kwargs) -> list[str]:
        seen: list[list[str]] = []

        def _fake_run(cmd, **_kw):
            seen.append(list(cmd))
            return types.SimpleNamespace(returncode=0, stdout=b"", stderr=b"")

        with mock.patch.object(corpus.subprocess, "run", side_effect=_fake_run):
            res = corpus.make_ref(
                "demo", self.repo, self.out_dir, self.empty_dir, self.jdk, "", 21, force=True, **kwargs
            )
        self.assertEqual(res["files"], 1)
        self.assertEqual(len(seen), 1)
        return seen[0]

    def test_make_ref_default_xmx_is_2g(self) -> None:
        cmd = self._run_make_ref()
        self.assertEqual(cmd[0], str(self.jdk / "bin" / "javac"))
        self.assertEqual(cmd[1], "-J-Xmx2g")

    def test_make_ref_custom_xmx_values(self) -> None:
        for xmx in ("8g", "5120m"):
            with self.subTest(xmx=xmx):
                cmd = self._run_make_ref(javac_xmx=xmx)
                self.assertEqual(cmd[1], f"-J-Xmx{xmx}")

    def test_main_forwards_javac_xmx_and_min_release(self) -> None:
        work = self.tmp / "work"
        repos_dir = work / "repos"
        out_dir = work / "corpus" / "out"
        empty_dir = work / "empty"
        cp_file = work / "corpus" / "cp"
        cp_file.parent.mkdir(parents=True, exist_ok=True)
        cp_file.write_text("", encoding="utf-8")
        (repos_dir / "r17").mkdir(parents=True, exist_ok=True)
        (repos_dir / "r25").mkdir(parents=True, exist_ok=True)

        tsv = self.tmp / "cohort.tsv"
        tsv.write_text(
            "name\turl\trevision\trelease\tfiles compared\n"
            "r17\thttps://example.invalid/r17.git\t0000\t17\t0\n"
            "r25\thttps://example.invalid/r25.git\t0000\t25\t0\n",
            encoding="utf-8",
        )

        def _fake_make_ref(name, _rp, _od, _ed, _jh, _cp, rel, force=False, javac_xmx="2g"):
            return dict(repo=name, total=1, files=1, classes=1, why="", rounds=1, rel=rel, secs=0.0, xmx=javac_xmx)

        cases = [
            (["ref", "--tsv", str(tsv)], 25, "2g"),
            (["ref", "--tsv", str(tsv), "--javac-xmx", "8g"], 25, "8g"),
            (["ref", "--tsv", str(tsv), "--only", "r17", "--javac-xmx", "5g"], 17, "5g"),
        ]
        for argv, expected_min_rel, expected_xmx in cases:
            with self.subTest(argv=argv):
                with (
                    mock.patch.object(sys, "argv", ["corpus.py", *argv]),
                    mock.patch.object(corpus, "work_paths", return_value=(work, repos_dir, out_dir, empty_dir, cp_file)),
                    mock.patch.object(corpus, "detect_java_home", return_value=self.jdk) as mock_detect,
                    mock.patch.object(corpus, "make_ref", side_effect=_fake_make_ref) as mock_ref,
                    redirect_stdout(io.StringIO()),
                ):
                    corpus.main()
                mock_detect.assert_called_once_with(min_release=expected_min_rel)
                self.assertTrue(mock_ref.called)
                for call in mock_ref.call_args_list:
                    self.assertEqual(call.args[8], expected_xmx)


if __name__ == "__main__":
    unittest.main()
