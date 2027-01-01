#!/usr/bin/env python3
"""Pure unit tests for incbench.py and incfuzz.py Linux portability helpers.

Never invokes javac, redeye, blood, or a live compiler.
"""
from __future__ import annotations

import importlib.util
import io
import os
import pathlib
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

sys.dont_write_bytecode = True

HERE = pathlib.Path(__file__).resolve().parent


def _load_modules():
    """Load incbench and incfuzz without requiring a real JDK on disk."""
    with tempfile.TemporaryDirectory() as td:
        fake_jdk = pathlib.Path(td) / "jdk"
        (fake_jdk / "bin").mkdir(parents=True)
        (fake_jdk / "bin" / "javac").write_text("", encoding="utf-8")
        (fake_jdk / "release").write_text('JAVA_VERSION="24.0.1"\n', encoding="utf-8")
        old_jh = os.environ.get("JAVA_HOME")
        os.environ["JAVA_HOME"] = str(fake_jdk)
        try:
            ib_spec = importlib.util.spec_from_file_location("incbench", HERE / "incbench.py")
            assert ib_spec is not None and ib_spec.loader is not None
            ib = importlib.util.module_from_spec(ib_spec)
            sys.modules["incbench"] = ib
            ib_spec.loader.exec_module(ib)

            if_spec = importlib.util.spec_from_file_location("incfuzz", HERE / "incfuzz.py")
            assert if_spec is not None and if_spec.loader is not None
            incf = importlib.util.module_from_spec(if_spec)
            sys.modules["incfuzz"] = incf
            if_spec.loader.exec_module(incf)
        finally:
            if old_jh is None:
                os.environ.pop("JAVA_HOME", None)
            else:
                os.environ["JAVA_HOME"] = old_jh
    return ib, incf


incbench, incfuzz = _load_modules()


def _parse_argfile_words(text: str) -> list[str]:
    """Python equivalent of redeye's @argfile tokenizer (for round-trip tests)."""
    out: list[str] = []
    cur: list[str] = []
    inside = False
    quote = ""
    i = 0
    while i < len(text):
        ch = text[i]
        i += 1
        space = ch in (" ", "\t", "\n", "\r", "\f")
        if quote:
            if ch in ("\n", "\r"):
                out.append("".join(cur))
                cur.clear()
                inside = False
                quote = ""
            elif ch == "\\":
                if i >= len(text):
                    raise ValueError("trailing backslash in quoted arg")
                c = text[i]
                i += 1
                if c in ("\n", "\r"):
                    while i < len(text) and text[i] in (" ", "\t", "\n", "\r", "\f"):
                        i += 1
                else:
                    cur.append({"n": "\n", "t": "\t", "r": "\r", "f": "\f"}.get(c, c))
            elif ch == quote:
                quote = ""
            else:
                cur.append(ch)
        elif space:
            if inside:
                out.append("".join(cur))
                cur.clear()
                inside = False
        elif ch == "#" and not inside:
            while i < len(text) and text[i] not in ("\n", "\r"):
                i += 1
        else:
            inside = True
            if ch in ('"', "'"):
                quote = ch
            else:
                cur.append(ch)
    if inside:
        out.append("".join(cur))
    return out


class ArgfileQuotingTests(unittest.TestCase):
    def test_plain_args_unchanged(self) -> None:
        args = ["--release", "17", "-proc:none", "-nowarn", "-cp", "/a/b.jar:/c/d.jar", "/tmp/Foo.java"]
        for a in args:
            self.assertEqual(incbench.quote_argfile_arg(a), a)

    def test_special_chars_round_trip(self) -> None:
        cases = [
            "",
            "/tmp/dir with spaces/Foo.java",
            "/tmp/tab\there/Foo.java",
            "/tmp/quote\"here/Foo.java",
            "/tmp/apostrophe's/Foo.java",
            "/tmp/back\\slash/Foo.java",
            "/tmp/#comment/Foo.java",
            "@leading-at.java",
            "/tmp/line\nbreak/Foo.java",
            "/tmp/cr\rff\f/Foo.java",
            "/tmp/a b\"c'd\\e#f.jar:/tmp/g h.jar",
        ]
        with tempfile.TemporaryDirectory() as td:
            argfile = pathlib.Path(td) / "sub" / "out.jar.args"
            incbench.write_argfile(argfile, cases)
            content = argfile.read_text(encoding="utf-8")
            self.assertEqual(_parse_argfile_words(content), cases)

    def test_empty_args_writes_empty_file(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            argfile = pathlib.Path(td) / "empty.args"
            incbench.write_argfile(argfile, [])
            self.assertEqual(argfile.read_text(encoding="utf-8"), "")

    def test_cold_writes_quoted_argfile(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_jar = os.path.join(td, "dir with space", "c.jar")
            src = os.path.join(td, "My #File's.java")
            fake_target = types.SimpleNamespace(
                args=lambda out: ["--release", "17", "-cp", f"{td}/a b.jar", "--output", out, src]
            )
            fake_cp = subprocess.CompletedProcess(["redeye"], 0, stdout="", stderr="")
            with mock.patch.object(incbench.subprocess, "run", return_value=fake_cp) as run_mock:
                incbench.cold("fake-redeye", fake_target, out_jar)
            self.assertTrue(run_mock.called)
            argfile_path = pathlib.Path(f"{out_jar}.args")
            self.assertTrue(argfile_path.is_file())
            parsed = _parse_argfile_words(argfile_path.read_text(encoding="utf-8"))
            self.assertEqual(parsed, fake_target.args(out_jar))
            self.assertEqual(run_mock.call_args.args[0], ["fake-redeye", f"@{argfile_path}"])


class JdkResolutionTests(unittest.TestCase):
    def _make_jdk(self, root: pathlib.Path, name: str, release: str | None) -> pathlib.Path:
        jdk = root / name
        (jdk / "bin").mkdir(parents=True, exist_ok=True)
        (jdk / "bin" / "javac").write_text("", encoding="utf-8")
        if release is not None:
            (jdk / "release").write_text(release, encoding="utf-8")
        return jdk

    def test_parse_java_version(self) -> None:
        cases = [
            ('JAVA_VERSION="1.8.0_402"\n', ("1.8.0_402", 8)),
            ('JAVA_VERSION="1.7.0_80"\n', ("1.7.0_80", 7)),
            ('JAVA_VERSION="17.0.12"\n', ("17.0.12", 17)),
            ('JAVA_VERSION="21.0.5"\n', ("21.0.5", 21)),
            ('JAVA_VERSION="24-ea"\n', ("24-ea", 24)),
            ('JAVA_VERSION="25"\n', ("25", 25)),
            ('OTHER_JAVA_VERSION="99"\n', (None, None)),
            ('JAVA_VERSION="unknown"\n', ("unknown", None)),
            ("", (None, None)),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(incbench.parse_java_version(text), expected)

    def test_resolve_prefers_valid_java_home(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            j21 = self._make_jdk(root, "jdk-21", 'JAVA_VERSION="21.0.5"\n')
            self._make_jdk(root, "jdk-24", 'JAVA_VERSION="24.0.1"\n')
            path, src = incbench.resolve_java_home(
                env_java_home=str(j21),
                search_pats=[str(root / "*")],
                which_javac="",
            )
            self.assertEqual(path, j21)
            self.assertEqual(src, "JAVA_HOME")

    def test_resolve_invalid_java_home_falls_back_with_tag(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            bad = root / "missing-jdk"
            self._make_jdk(root, "jdk-17", 'JAVA_VERSION="17.0.1"\n')
            j24 = self._make_jdk(root, "jdk-24", 'JAVA_VERSION="24.0.0"\n')
            path, src = incbench.resolve_java_home(
                env_java_home=str(bad),
                search_pats=[str(root / "*")],
                which_javac="",
            )
            self.assertEqual(path, j24)
            self.assertIn("auto-jdk24", src)
            self.assertIn("missing bin/javac", src)

    def test_resolve_picks_highest_when_no_jdk24(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            self._make_jdk(root, "jdk-8", 'JAVA_VERSION="1.8.0_402"\n')
            self._make_jdk(root, "jdk-17", 'JAVA_VERSION="17.0.1"\n')
            j21 = self._make_jdk(root, "jdk-21", 'JAVA_VERSION="21.0.5"\n')
            path, src = incbench.resolve_java_home(
                env_java_home="",
                search_pats=[str(root / "*")],
                which_javac="",
                use_env=False,
            )
            self.assertEqual(path, j21)
            self.assertEqual(src, "auto-highest")

    def test_resolve_falls_back_to_path_javac(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            j21 = self._make_jdk(root, "jdk-21", 'JAVA_VERSION="21.0.5"\n')
            path, src = incbench.resolve_java_home(
                env_java_home="",
                search_pats=[],
                which_javac=str(j21 / "bin" / "javac"),
                use_env=False,
            )
            self.assertEqual(path, j21.resolve())
            self.assertEqual(src, "PATH")

    def test_resolve_exits_when_no_jdk_found(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            incbench.resolve_java_home(
                env_java_home="/nonexistent/jdk",
                search_pats=[],
                which_javac="",
                use_env=False,
            )
        self.assertIn("missing bin/javac", str(ctx.exception))

    def test_format_jdk_banner_warnings(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            j21 = self._make_jdk(root, "jdk-21", 'JAVA_VERSION="21.0.5"\n')
            missing_work = root / "no-such-work"
            missing_cp = root / "no-such-cp"
            banner = incbench.format_jdk_banner(
                j21,
                "auto-highest; JAVA_HOME='/bad' missing bin/javac",
                tool="incfuzz.py",
                work=missing_work,
                cp_file=missing_cp,
                fuzz_javac="off",
                env_cp_explicit=True,
            )
            self.assertIn(f"javac={j21 / 'bin' / 'javac'}", banner)
            self.assertIn("version=21.0.5", banner)
            self.assertIn("FUZZ_JAVAC=off", banner)
            self.assertIn("ignored invalid JAVA_HOME", banner)
            self.assertIn("selected JDK major 21", banner)
            self.assertIn("REDEYE_WORK directory does not exist", banner)
            self.assertIn("REDEYE_CP file does not exist", banner)

    def test_format_jdk_banner_clean_jdk24(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            j24 = self._make_jdk(root, "jdk-24", 'JAVA_VERSION="24.0.1"\n')
            banner = incbench.format_jdk_banner(
                j24,
                "JAVA_HOME",
                tool="incfuzz.py",
                work=root,
                fuzz_javac="off",
            )
            self.assertNotIn("warning:", banner)
            self.assertIn("version=24.0.1", banner)


class StderrAndTargetHelpersTests(unittest.TestCase):
    def test_read_stderr_tail_cases(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            missing = pathlib.Path(td) / "absent.txt"
            self.assertEqual(incbench.read_stderr_tail(missing), "")

            empty = pathlib.Path(td) / "empty.txt"
            empty.write_text("", encoding="utf-8")
            self.assertEqual(incbench.read_stderr_tail(empty), "")

            log = pathlib.Path(td) / "worker.txt"
            lines = [f"line-{i:02d}" for i in range(50)]
            log.write_text("\n".join(lines) + "\n\n", encoding="utf-8")
            tail = incbench.read_stderr_tail(log, max_lines=3)
            self.assertEqual(tail, "line-47\nline-48\nline-49")

            # Byte truncation drops partial leading line cleanly.
            tail_bytes = incbench.read_stderr_tail(log, max_lines=40, max_bytes=20)
            self.assertTrue(tail_bytes.endswith("line-49"))
            for ln in tail_bytes.splitlines():
                self.assertTrue(ln.startswith("line-"))

    def test_resolve_target_paths(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            work = pathlib.Path(td)
            aq = work / "bz" / "aq.json"
            cp = work / "corpus" / "cp"
            with self.assertRaises(FileNotFoundError) as ctx:
                incbench.resolve_target_paths("gson", work, aq, cp)
            msg = str(ctx.exception)
            self.assertIn("gson", msg)
            self.assertIn(f"REDEYE_WORK={work}", msg)
            self.assertIn(f"REDEYE_AQ_JSON={aq}", msg)
            self.assertIn(f"REDEYE_CP={cp}", msg)

            out_dir = work / "corpus" / "out" / "gson"
            out_dir.mkdir(parents=True)
            (out_dir / "files").write_text("A.java\n", encoding="utf-8")
            (out_dir / "ref.json").write_text('{"rel": 17}\n', encoding="utf-8")
            fp, rp = incbench.resolve_target_paths("gson", work, aq, cp)
            self.assertEqual(fp, out_dir / "files")
            self.assertEqual(rp, out_dir / "ref.json")

    def test_format_worker_failure(self) -> None:
        long_out = "\n".join(f"out-{i}" for i in range(60))
        resp = types.SimpleNamespace(output=long_out)
        text = incfuzz.format_worker_failure(
            "warm-up failed",
            resp=resp,
            stderr_tail="panic: boom",
            stderr_path="/tmp/worker-1-stderr.txt",
        )
        self.assertIn("warm-up failed", text)
        self.assertNotIn("out-10\n", text)
        self.assertIn("out-59", text)
        self.assertIn("worker stderr tail (/tmp/worker-1-stderr.txt)", text)
        self.assertIn("panic: boom", text)

    def test_worker_run_surfaces_stderr_tail_on_eof(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            stderr_path = pathlib.Path(td) / "worker-99-stderr.txt"
            stderr_fh = open(stderr_path, "a+", encoding="utf-8")
            stderr_fh.write("fatal: simulated crash\n")
            stderr_fh.flush()
            try:
                fake_proc = types.SimpleNamespace(
                    stdin=io.BytesIO(),
                    stdout=io.BytesIO(b""),  # Immediate EOF
                    poll=lambda: -11,
                )
                worker = object.__new__(incbench.Worker)
                worker.stderr_path = str(stderr_path)
                worker._stderr_fh = stderr_fh
                worker.p = fake_proc
                worker.cpu = lambda: 0.0
                fake_target = types.SimpleNamespace(
                    args=lambda out: ["--output", out],
                    inputs=lambda: [],
                )
                with self.assertRaises(RuntimeError) as ctx:
                    worker.run(fake_target, os.path.join(td, "w.jar"))
                msg = str(ctx.exception)
                self.assertIn("exit=-11", msg)
                self.assertIn("worker stderr tail", msg)
                self.assertIn("fatal: simulated crash", msg)
            finally:
                stderr_fh.close()

    def test_verdict_warm_and_cold(self) -> None:
        self.assertEqual(incfuzz.verdict(types.SimpleNamespace(exit_code=0, output="ok")), 0)
        self.assertEqual(
            incfuzz.verdict(types.SimpleNamespace(exit_code=1, output="x\nreason=A.java:1: syntax\n")),
            "A.java:1: syntax",
        )
        self.assertEqual(
            incfuzz.verdict(types.SimpleNamespace(returncode=0, stderr="")),
            0,
        )
        self.assertEqual(
            incfuzz.verdict(types.SimpleNamespace(returncode=1, stderr="-> Normal: A.java:1: err\n")),
            "A.java:1: err",
        )


if __name__ == "__main__":
    unittest.main()
