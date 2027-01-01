#!/usr/bin/env python3
"""Unit tests for tools/corpus/corpus.py rd accounting (pure stdlib, mocked subprocess)."""
from __future__ import annotations

import importlib.util
import io
import json
import os
import pathlib
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
CORPUS_PATH = HERE / "corpus.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("corpus_mod", CORPUS_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


corpus = _load_module()


def _setup_repo(
    out_dir: pathlib.Path,
    name: str,
    *,
    files: int = 10,
    rel: int = 21,
    ref_classes: dict[str, bytes] | None = None,
) -> pathlib.Path:
    repo_dir = out_dir / name
    repo_dir.mkdir(parents=True, exist_ok=True)
    (repo_dir / "ref.json").write_text(json.dumps({"repo": name, "files": files, "rel": rel}))
    (repo_dir / "files").write_text("Foo.java\n")
    ref_dir = repo_dir / "ref"
    ref_dir.mkdir(parents=True, exist_ok=True)
    for rel_path, content in (ref_classes or {"pkg/Foo.class": b"\xca\xfe\xba\xbe"}).items():
        p = ref_dir / rel_path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
    return repo_dir


def _fake_run(
    *,
    returncode: int = 0,
    stderr: str = "",
    write_classes: dict[str, bytes] | None = None,
    timeout: bool = False,
):
    def _runner(cmd, **kwargs):
        if timeout:
            raise subprocess.TimeoutExpired(cmd=cmd, timeout=kwargs.get("timeout", 600))
        if write_classes:
            d_idx = cmd.index("-d") + 1
            rd_dir = pathlib.Path(cmd[d_idx])
            for rel_path, content in write_classes.items():
                p = rd_dir / rel_path
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(content)
        return subprocess.CompletedProcess(
            args=cmd,
            returncode=returncode,
            stdout=b"",
            stderr=stderr.encode("utf-8"),
        )

    return _runner


class TestRunRdOneAccounting(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._tmp.name)
        self.out_dir = self.tmp / "out"
        self.java_home = self.tmp / "jdk"
        self.exe = str(self.tmp / "fake-redeye")
        self.cp = ""

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_clean_hottest(self) -> None:
        cls = {"pkg/Foo.class": b"\xca\xfe\xba\xbe"}
        _setup_repo(self.out_dir, "hot", files=10, ref_classes=cls)
        with mock.patch.object(
            corpus.subprocess,
            "run",
            side_effect=_fake_run(returncode=0, stderr="[redeye] tier=Hottest\n", write_classes=cls),
        ):
            r = corpus.run_rd_one("hot", self.out_dir, self.java_home, self.exe, self.cp)
        assert r is not None
        self.assertEqual(r["rc"], 0)
        self.assertFalse(r["timed_out"])
        self.assertEqual(r["tier"], "Hottest")
        self.assertTrue(r["hottest"])
        self.assertFalse(r["mixed"])
        self.assertFalse(r["normal"])
        self.assertTrue(r["identical"])
        self.assertEqual(r["files_native"], 10)
        self.assertEqual(r["files_javac"], 0)

    def test_clean_mixed(self) -> None:
        cls = {"pkg/Foo.class": b"\xca\xfe\xba\xbe"}
        _setup_repo(self.out_dir, "mix", files=10, ref_classes=cls)
        with mock.patch.object(
            corpus.subprocess,
            "run",
            side_effect=_fake_run(
                returncode=0,
                stderr="[redeye] tier=Hottest+Normal native=8 javac=2\n",
                write_classes=cls,
            ),
        ):
            r = corpus.run_rd_one("mix", self.out_dir, self.java_home, self.exe, self.cp)
        assert r is not None
        self.assertEqual(r["rc"], 0)
        self.assertFalse(r["timed_out"])
        self.assertEqual(r["tier"], "Hottest+Normal native=8 javac=2")
        self.assertFalse(r["hottest"])
        self.assertTrue(r["mixed"])
        self.assertFalse(r["normal"])
        self.assertTrue(r["identical"])
        self.assertEqual(r["files_native"], 8)
        self.assertEqual(r["files_javac"], 2)

    def test_mixed_unparseable_javac_count_falls_back_to_all_files(self) -> None:
        cls = {"pkg/Foo.class": b"\xca\xfe\xba\xbe"}
        _setup_repo(self.out_dir, "mix_bad", files=10, ref_classes=cls)
        with mock.patch.object(
            corpus.subprocess,
            "run",
            side_effect=_fake_run(
                returncode=0,
                stderr="[redeye] tier=Hottest+Normal javac=oops\n",
                write_classes=cls,
            ),
        ):
            r = corpus.run_rd_one("mix_bad", self.out_dir, self.java_home, self.exe, self.cp)
        assert r is not None
        self.assertTrue(r["mixed"])
        self.assertEqual(r["files_native"], 0)
        self.assertEqual(r["files_javac"], 10)

    def test_double_tier_fallback_to_normal(self) -> None:
        cls = {"pkg/Foo.class": b"\xca\xfe\xba\xbe"}
        _setup_repo(self.out_dir, "fallback", files=10, ref_classes=cls)
        stderr = (
            "[redeye] tier=Hottest+Normal native=8 javac=2\n"
            "[redeye] fallback: Hottest+Normal -> Normal (unsupported)\n"
            "[redeye] tier=Normal reason=unsupported\n"
            "[redeye] tier=Normal\n"
        )
        with mock.patch.object(
            corpus.subprocess,
            "run",
            side_effect=_fake_run(returncode=0, stderr=stderr, write_classes=cls),
        ):
            r = corpus.run_rd_one("fallback", self.out_dir, self.java_home, self.exe, self.cp)
        assert r is not None
        self.assertEqual(r["rc"], 0)
        self.assertFalse(r["timed_out"])
        self.assertEqual(r["tier"], "Hottest+Normal native=8 javac=2,Normal")
        self.assertFalse(r["hottest"])
        self.assertFalse(r["mixed"])
        self.assertTrue(r["normal"])
        self.assertTrue(r["identical"])
        self.assertEqual(r["files_native"], 0)
        self.assertEqual(r["files_javac"], 10)
        self.assertIn("-> Normal", r["why"])

    def test_crash_before_tier_print(self) -> None:
        _setup_repo(self.out_dir, "crash_early", files=10)
        with mock.patch.object(
            corpus.subprocess,
            "run",
            side_effect=_fake_run(returncode=2, stderr="fatal error\n"),
        ):
            r = corpus.run_rd_one("crash_early", self.out_dir, self.java_home, self.exe, self.cp)
        assert r is not None
        self.assertEqual(r["rc"], 2)
        self.assertFalse(r["timed_out"])
        self.assertEqual(r["tier"], "")
        self.assertFalse(r["hottest"])
        self.assertFalse(r["mixed"])
        self.assertFalse(r["normal"])
        self.assertFalse(r["identical"])
        self.assertEqual(r["files_native"], 0)
        self.assertEqual(r["files_javac"], 10)
        self.assertEqual(r["differ"], 1)

    def test_crash_after_tier_print_not_counted_in_tier_or_identical(self) -> None:
        cls = {"pkg/Foo.class": b"\xca\xfe\xba\xbe"}
        for name, tier_line in [
            ("crash_hottest", "[redeye] tier=Hottest\n"),
            ("crash_mixed", "[redeye] tier=Hottest+Normal native=7 javac=3\n"),
            ("crash_normal", "[redeye] tier=Normal\n"),
        ]:
            with self.subTest(name=name):
                _setup_repo(self.out_dir, name, files=10, ref_classes=cls)
                with mock.patch.object(
                    corpus.subprocess,
                    "run",
                    side_effect=_fake_run(returncode=139, stderr=tier_line, write_classes=cls),
                ):
                    r = corpus.run_rd_one(name, self.out_dir, self.java_home, self.exe, self.cp)
                assert r is not None
                self.assertEqual(r["rc"], 139)
                self.assertFalse(r["timed_out"])
                self.assertFalse(r["hottest"])
                self.assertFalse(r["mixed"])
                self.assertFalse(r["normal"])
                self.assertFalse(r["identical"])
                self.assertEqual(r["files_native"], 0)
                self.assertEqual(r["files_javac"], 10)

    def test_timeout_records_timed_out_and_none_rc(self) -> None:
        _setup_repo(self.out_dir, "slow", files=10)
        with mock.patch.object(
            corpus.subprocess,
            "run",
            side_effect=_fake_run(timeout=True),
        ):
            r = corpus.run_rd_one("slow", self.out_dir, self.java_home, self.exe, self.cp)
        assert r is not None
        self.assertIsNone(r["rc"])
        self.assertTrue(r["timed_out"])
        self.assertFalse(r["hottest"])
        self.assertFalse(r["mixed"])
        self.assertFalse(r["normal"])
        self.assertFalse(r["identical"])
        self.assertEqual(r["files_native"], 0)
        self.assertEqual(r["files_javac"], 10)


class TestMainRdPreflightAndSummary(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._tmp.name)
        self.work = self.tmp / "work"
        self.out_dir = self.work / "corpus" / "out"
        self.cp_file = self.work / "corpus" / "cp"
        self.cp_file.parent.mkdir(parents=True, exist_ok=True)
        self.cp_file.write_text("\n")
        self.tsv = self.tmp / "repos.tsv"
        self.exe = self.tmp / "fake-redeye"
        self.exe.write_text("#!/bin/sh\nexit 0\n")
        self.exe.chmod(self.exe.stat().st_mode | stat.S_IXUSR)
        self.json_out = self.tmp / "out.json"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _write_tsv(self, names: list[str]) -> None:
        lines = ["name\turl\trev\trel\tfiles"]
        for n in names:
            lines.append(f"{n}\thttps://example.invalid/{n}.git\tdeadbeef\t21\t10")
        self.tsv.write_text("\n".join(lines) + "\n")

    def _run_main(self, exe_path: pathlib.Path, *, env_extra: dict[str, str] | None = None):
        argv = [
            "corpus.py",
            "rd",
            "--tsv",
            str(self.tsv),
            "--exe",
            str(exe_path),
            "--json-out",
            str(self.json_out),
            "-j",
            "1",
        ]
        env = {"REDEYE_WORK": str(self.work)}
        if env_extra:
            env.update(env_extra)
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            mock.patch.dict(os.environ, env, clear=False),
            mock.patch.object(sys, "argv", argv),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            with self.assertRaises(SystemExit) as ctx:
                corpus.main()
        return ctx.exception.code, stdout.getvalue(), stderr.getvalue()

    def test_missing_exe_fails_before_thread_pool(self) -> None:
        self._write_tsv(["a"])
        missing = self.tmp / "does-not-exist"
        with (
            mock.patch.object(corpus, "detect_java_home") as mock_jdk,
            mock.patch.object(corpus.cf, "ThreadPoolExecutor") as mock_pool,
        ):
            code, _out, err = self._run_main(missing)
        self.assertNotEqual(code, 0)
        self.assertIn("not found or not executable", str(code) + err)
        mock_jdk.assert_not_called()
        mock_pool.assert_not_called()

    def test_non_executable_file_fails_before_thread_pool(self) -> None:
        self._write_tsv(["a"])
        non_exec = self.tmp / "not-exec"
        non_exec.write_text("plain file\n")
        non_exec.chmod(0o644)
        with (
            mock.patch.object(corpus, "detect_java_home") as mock_jdk,
            mock.patch.object(corpus.cf, "ThreadPoolExecutor") as mock_pool,
        ):
            code, _out, err = self._run_main(non_exec)
        self.assertNotEqual(code, 0)
        self.assertIn("not found or not executable", str(code) + err)
        mock_jdk.assert_not_called()
        mock_pool.assert_not_called()

    def test_directory_as_exe_fails_before_thread_pool(self) -> None:
        self._write_tsv(["a"])
        dir_exe = self.tmp / "some-dir"
        dir_exe.mkdir()
        with (
            mock.patch.object(corpus, "detect_java_home") as mock_jdk,
            mock.patch.object(corpus.cf, "ThreadPoolExecutor") as mock_pool,
        ):
            code, _out, err = self._run_main(dir_exe)
        self.assertNotEqual(code, 0)
        self.assertIn("not found or not executable", str(code) + err)
        mock_jdk.assert_not_called()
        mock_pool.assert_not_called()

    def test_summary_tracks_crashes_separately_and_exits_nonzero(self) -> None:
        names = ["r_hot", "r_mix", "r_fb", "r_crash", "r_timeout"]
        self._write_tsv(names)
        cls = {"pkg/Foo.class": b"\xca\xfe\xba\xbe"}
        for n in names:
            _setup_repo(self.out_dir, n, files=10, ref_classes=cls)

        def _dispatch(cmd, **kwargs):
            cwd_name = pathlib.Path(kwargs["cwd"]).name
            if cwd_name == "r_hot":
                return _fake_run(returncode=0, stderr="[redeye] tier=Hottest\n", write_classes=cls)(cmd, **kwargs)
            if cwd_name == "r_mix":
                return _fake_run(
                    returncode=0,
                    stderr="[redeye] tier=Hottest+Normal native=7 javac=3\n",
                    write_classes=cls,
                )(cmd, **kwargs)
            if cwd_name == "r_fb":
                return _fake_run(
                    returncode=0,
                    stderr="[redeye] tier=Hottest+Normal native=7 javac=3\n[redeye] tier=Normal\n",
                    write_classes=cls,
                )(cmd, **kwargs)
            if cwd_name == "r_crash":
                return _fake_run(returncode=1, stderr="[redeye] tier=Hottest\n", write_classes=cls)(cmd, **kwargs)
            if cwd_name == "r_timeout":
                return _fake_run(timeout=True)(cmd, **kwargs)
            raise AssertionError(f"unexpected repo {cwd_name}")

        with (
            mock.patch.object(corpus, "detect_java_home", return_value=self.tmp / "jdk"),
            mock.patch.object(corpus.subprocess, "run", side_effect=_dispatch),
        ):
            code, out, _err = self._run_main(self.exe)

        self.assertEqual(code, 1)
        self.assertIn("rc=TIMEOUT", out)
        self.assertIn("Crashes / timeouts:", out)

        data = json.loads(self.json_out.read_text())
        s = data["summary"]
        self.assertEqual(s["hottest"], 1)
        self.assertEqual(s["hottest_identical"], 1)
        self.assertEqual(s["mixed"], 1)
        self.assertEqual(s["mixed_identical"], 1)
        self.assertEqual(s["normal"], 1)
        self.assertEqual(s["crashes"], 2)
        self.assertEqual(s["crash_repos"], ["r_crash", "r_timeout"])
        self.assertEqual(s["total_repos"], 5)
        self.assertEqual(s["hottest"] + s["mixed"] + s["normal"] + s["crashes"], s["total_repos"])
        self.assertEqual(s["files_native"], 17)
        self.assertEqual(s["files_javac"], 33)

    def test_clean_run_exits_zero(self) -> None:
        self._write_tsv(["r_hot"])
        cls = {"pkg/Foo.class": b"\xca\xfe\xba\xbe"}
        _setup_repo(self.out_dir, "r_hot", files=5, ref_classes=cls)
        with (
            mock.patch.object(corpus, "detect_java_home", return_value=self.tmp / "jdk"),
            mock.patch.object(
                corpus.subprocess,
                "run",
                side_effect=_fake_run(returncode=0, stderr="[redeye] tier=Hottest\n", write_classes=cls),
            ),
        ):
            code, _out, _err = self._run_main(self.exe)
        self.assertEqual(code, 0)
        s = json.loads(self.json_out.read_text())["summary"]
        self.assertEqual(s["crashes"], 0)
        self.assertEqual(s["crash_repos"], [])
        self.assertEqual(s["diff_repos"], [])

    def test_crash_with_no_byte_diffs_still_exits_nonzero(self) -> None:
        self._write_tsv(["r_crash"])
        cls = {"pkg/Foo.class": b"\xca\xfe\xba\xbe"}
        _setup_repo(self.out_dir, "r_crash", files=5, ref_classes=cls)
        with (
            mock.patch.object(corpus, "detect_java_home", return_value=self.tmp / "jdk"),
            mock.patch.object(
                corpus.subprocess,
                "run",
                side_effect=_fake_run(returncode=1, stderr="[redeye] tier=Hottest\n", write_classes=cls),
            ),
        ):
            code, _out, _err = self._run_main(self.exe)
        self.assertEqual(code, 1)
        s = json.loads(self.json_out.read_text())["summary"]
        self.assertEqual(s["classes_differ"], 0)
        self.assertEqual(s["classes_extra"], 0)
        self.assertEqual(s["crashes"], 1)
        self.assertEqual(s["crash_repos"], ["r_crash"])
        self.assertEqual(s["hottest"], 0)
        self.assertEqual(s["mixed"], 0)
        self.assertEqual(s["normal"], 0)


if __name__ == "__main__":
    unittest.main()
