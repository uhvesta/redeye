"""Stdlib unit tests for GCJ modjars/ref17 resolution and pq.sh Linux checks."""
from __future__ import annotations

import contextlib
import importlib
import io
import json
import os
import pathlib
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

_HERE = str(pathlib.Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import common  # noqa: E402
import mk  # noqa: E402

PQ_SH = pathlib.Path(__file__).resolve().parent.parent / "pq.sh"


def _make_exec(path: pathlib.Path, body: str) -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


class TestMkResolveModjar(unittest.TestCase):
    def test_prefers_modjars_over_ref17(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            g = pathlib.Path(td)
            m_jar = g / "modjars" / "grp__mod.jar"
            r_jar = g / "ref17" / "grp__mod.jar"
            m_jar.parent.mkdir(parents=True)
            r_jar.parent.mkdir(parents=True)
            m_jar.write_bytes(b"mod")
            r_jar.write_bytes(b"ref")

            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("MODJARS_DIR", None)
                path, exists = mk.resolve_modjar("@grp/mod", g)
            self.assertTrue(exists)
            self.assertEqual(path, str(m_jar))

    def test_falls_back_to_ref17(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            g = pathlib.Path(td)
            r_jar = g / "ref17" / "a__b__c.jar"
            r_jar.parent.mkdir(parents=True)
            r_jar.write_bytes(b"ref")

            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("MODJARS_DIR", None)
                path, exists = mk.resolve_modjar("@a/b/c", g)
            self.assertTrue(exists)
            self.assertEqual(path, str(r_jar))

    def test_falls_back_to_custom_release_ref_dir(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            g = pathlib.Path(td)
            r_jar = g / "ref21" / "grp__mod.jar"
            r_jar.parent.mkdir(parents=True)
            r_jar.write_bytes(b"ref21")

            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("MODJARS_DIR", None)
                path, exists = mk.resolve_modjar("@grp/mod", g, release="21")
            self.assertTrue(exists)
            self.assertEqual(path, str(r_jar))

    def test_falls_back_to_modjars_release_dir(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            g = pathlib.Path(td)
            m17_jar = g / "modjars17" / "grp__mod.jar"
            m17_jar.parent.mkdir(parents=True)
            m17_jar.write_bytes(b"m17")

            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("MODJARS_DIR", None)
                path, exists = mk.resolve_modjar("@grp/mod", g, release="17")
            self.assertTrue(exists)
            self.assertEqual(path, str(m17_jar))

    def test_missing_everywhere_reports_false_and_modjars_path(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            g = pathlib.Path(td)
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("MODJARS_DIR", None)
                path, exists = mk.resolve_modjar("@grp/missing", g)
            self.assertFalse(exists)
            self.assertEqual(path, str(g / "modjars" / "grp__missing.jar"))

    def test_modjars_dir_env_absolute_is_strict(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            g = pathlib.Path(td) / "gcj"
            custom = pathlib.Path(td) / "custom"
            g.mkdir()
            custom.mkdir()
            m_jar = g / "modjars" / "grp__mod.jar"
            m_jar.parent.mkdir(parents=True)
            m_jar.write_bytes(b"mod")

            with mock.patch.dict(os.environ, {"MODJARS_DIR": str(custom)}, clear=False):
                path, exists = mk.resolve_modjar("@grp/mod", g)
            self.assertFalse(exists)
            self.assertEqual(path, str(custom / "grp__mod.jar"))

            c_jar = custom / "grp__mod.jar"
            c_jar.write_bytes(b"custom")
            with mock.patch.dict(os.environ, {"MODJARS_DIR": str(custom)}, clear=False):
                path, exists = mk.resolve_modjar("@grp/mod", g)
            self.assertTrue(exists)
            self.assertEqual(path, str(c_jar))

    def test_modjars_dir_env_relative_resolves_under_gcj_dir(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            g = pathlib.Path(td)
            r_jar = g / "ref21" / "grp__mod.jar"
            r_jar.parent.mkdir(parents=True)
            r_jar.write_bytes(b"ref21")

            with mock.patch.dict(os.environ, {"MODJARS_DIR": "ref21"}, clear=False):
                path, exists = mk.resolve_modjar("@grp/mod", g)
            self.assertTrue(exists)
            self.assertEqual(path, str(r_jar))

    def test_explicit_modjars_dir_arg_overrides_env(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            g = pathlib.Path(td)
            override = g / "override"
            override.mkdir()
            o_jar = override / "grp__mod.jar"
            o_jar.write_bytes(b"override")

            with mock.patch.dict(os.environ, {"MODJARS_DIR": "nonexistent"}, clear=False):
                path, exists = mk.resolve_modjar("@grp/mod", g, modjars_dir=str(override))
            self.assertTrue(exists)
            self.assertEqual(path, str(o_jar))


class TestMkResolveGenDir(unittest.TestCase):
    def test_prefers_gen_over_gen17(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            g = pathlib.Path(td)
            d1 = g / "gen" / "grp__mod"
            d2 = g / "gen17" / "grp__mod"
            d1.mkdir(parents=True)
            d2.mkdir(parents=True)
            self.assertEqual(mk.resolve_gen_dir("grp/mod", g), str(d1))

    def test_falls_back_to_gen_release(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            g = pathlib.Path(td)
            d2 = g / "gen17" / "grp__mod"
            d2.mkdir(parents=True)
            self.assertEqual(mk.resolve_gen_dir("grp/mod", g), str(d2))

            d21 = g / "gen21" / "grp__mod"
            d21.mkdir(parents=True)
            self.assertEqual(mk.resolve_gen_dir("grp/mod", g, release="21"), str(d21))


class TestMkBuildProfileAndMain(unittest.TestCase):
    def _setup_fixture(self, td: str) -> tuple[pathlib.Path, pathlib.Path]:
        root = pathlib.Path(td)
        g = root / "gcj"
        repo = root / "repo"
        g.mkdir()
        src_dir = repo / "grp" / "app" / "src" / "main" / "java"
        src_dir.mkdir(parents=True)
        (src_dir / "B.java").write_text("class B {}\n", encoding="utf-8")
        (src_dir / "A.java").write_text("class A {}\n", encoding="utf-8")
        (src_dir / "ignore.txt").write_text("nope\n", encoding="utf-8")

        gen_dir = g / "gen17" / "grp__app"
        gen_dir.mkdir(parents=True)
        (gen_dir / "Gen.java").write_text("class Gen {}\n", encoding="utf-8")

        ref_jar = g / "ref17" / "grp__dep.jar"
        ref_jar.parent.mkdir(parents=True)
        ref_jar.write_bytes(b"dep")

        plan = {
            "grp/app#main": {
                "src": "src/main/java",
                "cp": ["@grp/dep", "@grp/missing", "/ext/lib.jar"],
            }
        }
        (g / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        return g, repo

    def test_build_profile_uses_ref17_and_gen17_fallbacks(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            g, repo = self._setup_fixture(td)
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("MODJARS_DIR", None)
                files, missing = mk.build_profile("grp/app#main", "sample", g_dir=g, repo=repo)

            self.assertEqual(missing, ["@grp/missing"])
            cp = (g / "prof" / "sample.cp").read_text(encoding="utf-8")
            self.assertEqual(
                cp,
                ":".join(
                    [
                        str(g / "ref17" / "grp__dep.jar"),
                        str(g / "modjars" / "grp__missing.jar"),
                        "/ext/lib.jar",
                    ]
                ),
            )
            self.assertEqual(
                [pathlib.Path(f).name for f in files],
                ["A.java", "B.java"],
            )
            # gen dir name follows module.replace('/', '__')
            (g / "gen17" / "grp__app#main").mkdir(parents=True)
            (g / "gen17" / "grp__app#main" / "Gen2.java").write_text("class Gen2 {}\n", encoding="utf-8")
            files2, _ = mk.build_profile("grp/app#main", "sample2", g_dir=g, repo=repo)
            self.assertEqual([pathlib.Path(f).name for f in files2], ["A.java", "B.java", "Gen2.java"])
            written = (g / "prof" / "sample2.files").read_text(encoding="utf-8").splitlines()
            self.assertEqual(written, files2)

    def test_main_uses_env_and_optional_release_arg(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            g, repo = self._setup_fixture(td)
            r21 = g / "ref21" / "grp__dep.jar"
            r21.parent.mkdir(parents=True)
            r21.write_bytes(b"dep21")
            env = {
                "GCJ_DIR": str(g),
                "GCJ_REPO": str(repo),
            }
            buf = io.StringIO()
            with mock.patch.dict(os.environ, env, clear=False):
                os.environ.pop("MODJARS_DIR", None)
                with contextlib.redirect_stdout(buf):
                    rc = mk.main(["grp/app#main", "r21", "21"])
            self.assertEqual(rc, 0)
            self.assertEqual(buf.getvalue().strip(), "2 ['@grp/missing']")
            cp = (g / "prof" / "r21.cp").read_text(encoding="utf-8")
            self.assertIn(str(r21), cp.split(":"))

    def test_main_usage_error(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            rc = mk.main(["only-one"])
        self.assertEqual(rc, 2)
        self.assertIn("usage: mk.py", buf.getvalue())

    def test_build_profile_skips_module_info_matching_run2(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            g, repo = self._setup_fixture(td)
            src_dir = repo / "grp" / "app" / "src" / "main" / "java"
            (src_dir / "module-info.java").write_text("module grp.app {}\n", encoding="utf-8")
            (src_dir / "package-info.java").write_text("package grp.app;\n", encoding="utf-8")
            nested = src_dir / "sub"
            nested.mkdir()
            (nested / "module-info.java").write_text("module grp.sub {}\n", encoding="utf-8")
            (nested / "C.java").write_text("class C {}\n", encoding="utf-8")

            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("MODJARS_DIR", None)
                files, _ = mk.build_profile("grp/app#main", "modular", g_dir=g, repo=repo)

            self.assertEqual(
                [pathlib.Path(f).name for f in files],
                ["A.java", "B.java", "package-info.java", "C.java"],
            )
            written = (g / "prof" / "modular.files").read_text(encoding="utf-8").splitlines()
            self.assertEqual(written, files)

            fake_jdk = root / "jdk"
            _make_exec(fake_jdk / "bin" / "javac", "#!/bin/sh\nexit 0\n")
            env = {
                "REDEYE_WORK": str(root),
                "GCJ_DIR": str(g),
                "GCJ_REPO": str(repo),
                "JAVA_HOME": str(fake_jdk),
            }
            with mock.patch.dict(os.environ, env, clear=False), mock.patch("shutil.rmtree"):
                if "run2" in sys.modules:
                    run2 = importlib.reload(sys.modules["run2"])
                else:
                    run2 = importlib.import_module("run2")
                self.assertEqual(run2.sources("grp/app#main", 17), files)


class TestRun2RefPaths(unittest.TestCase):
    def test_run2_jar_and_cpath_use_ref_release_dir(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            fake_jdk = root / "jdk"
            _make_exec(fake_jdk / "bin" / "javac", "#!/bin/sh\nexit 0\n")
            g = root / "gcj"
            repo = root / "repo"
            g.mkdir()
            repo.mkdir()
            env = {
                "REDEYE_WORK": str(root),
                "GCJ_DIR": str(g),
                "GCJ_REPO": str(repo),
                "JAVA_HOME": str(fake_jdk),
            }
            with mock.patch.dict(os.environ, env, clear=False), mock.patch("shutil.rmtree"):
                if "run2" in sys.modules:
                    run2 = importlib.reload(sys.modules["run2"])
                else:
                    run2 = importlib.import_module("run2")
                run2.plan = {"grp/app": {"cp": ["@grp/dep", "/ext/a.jar"]}}
                self.assertEqual(run2.jar("grp/dep", 17), str(g / "ref17" / "grp__dep.jar"))
                self.assertEqual(run2.jar("grp/dep", 21), str(g / "ref21" / "grp__dep.jar"))
                self.assertEqual(
                    run2.cpath("grp/app", 17),
                    f"{g / 'ref17' / 'grp__dep.jar'}:/ext/a.jar",
                )


class TestCommonWriteCpArgfile(unittest.TestCase):
    def test_strips_cr_and_lf_from_cp(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            arg_path = root / "prof" / "df.cp.arg"
            ret = common.write_cp_argfile(arg_path, "/ext/a.jar:\r\n/ext/b.jar\r/ext/c.jar\r\n")
            self.assertEqual(ret, f"@{arg_path}")
            self.assertEqual(arg_path.read_bytes(), b"-cp\n/ext/a.jar:/ext/b.jar/ext/c.jar\n")

    def test_strips_cr_and_lf_with_quoting(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            arg_path = root / "cp.arg"
            common.write_cp_argfile(arg_path, "/path with space/a.jar\r\n:/ext/b.jar\r")
            self.assertEqual(arg_path.read_bytes(), b'-cp\n"/path with space/a.jar:/ext/b.jar"\n')

    def test_crlf_only_falls_back_to_empty_dir(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            arg_path = root / "cp.arg"
            with mock.patch.dict(os.environ, {"REDEYE_WORK": str(root)}, clear=False):
                common.write_cp_argfile(arg_path, "\r\n  \r\n")
            expected = f"-cp\n{root / 'empty'}\n".encode("utf-8")
            self.assertEqual(arg_path.read_bytes(), expected)
            self.assertTrue((root / "empty").is_dir())


class TestPqShLinux(unittest.TestCase):
    def test_pq_sh_has_no_unguarded_rm_rf_and_passes_bash_n(self) -> None:
        res = subprocess.run(["bash", "-n", str(PQ_SH)], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)
        txt = PQ_SH.read_text(encoding="utf-8")
        rm_lines = [line.strip() for line in txt.splitlines() if "rm -rf" in line]
        self.assertTrue(rm_lines)
        for line in rm_lines:
            self.assertIn("rm -rf -- ", line)
            self.assertIn("$OUT", line)
        self.assertIn("validate_out", txt)
        self.assertNotIn("rc = proc.wait()", txt)

    def test_pq_sh_runs_with_explicit_java_home_and_preserves_rc(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            work = pathlib.Path(td) / "work"
            gcj = pathlib.Path(td) / "custom-gcj"
            fake_jdk = pathlib.Path(td) / "jdk"
            work.mkdir()
            (gcj / "prof").mkdir(parents=True)
            (gcj / "ref17").mkdir(parents=True)
            _make_exec(fake_jdk / "bin" / "javac", "#!/bin/sh\nexit 0\n")

            df_name = "java-dialogflow__proto-google-cloud-dialogflow-v2"
            (gcj / "prof" / "df.cp").write_text("/ext/dep.jar\n", encoding="utf-8")
            (gcj / "ref17" / f"{df_name}.files").write_text("/ext/Main.java\n", encoding="utf-8")
            with zipfile.ZipFile(gcj / "ref17" / f"{df_name}.jar", "w") as zf:
                zf.writestr("Main.class", b"\xca\xfe\xba\xbe")

            fake_exe = _make_exec(
                pathlib.Path(td) / "fake-exe",
                "#!/usr/bin/env python3\n"
                "import os, sys\n"
                f"assert os.environ.get('JAVA_HOME') == {str(fake_jdk)!r}, os.environ.get('JAVA_HOME')\n"
                "d = sys.argv[sys.argv.index('-d') + 1]\n"
                "with open(os.path.join(d, 'Main.class'), 'wb') as fh:\n"
                "    fh.write(b'\\xca\\xfe\\xba\\xbe')\n"
                "sys.exit(3)\n",
            )

            env = dict(os.environ)
            env.update(
                {
                    "REDEYE_WORK": str(work),
                    "GCJ_DIR": str(gcj),
                    "JAVA_HOME": str(fake_jdk),
                    "PQ_REPOS": "",
                    "PQ_TIMER": "py",
                }
            )
            res = subprocess.run(
                ["bash", str(PQ_SH), str(fake_exe)],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("dialogflow", res.stdout)
            self.assertIn("rc=3", res.stdout)
            self.assertIn("classes     1 differ    0 extra    0", res.stdout)
            self.assertEqual(list(work.glob("pq.*")), [])


if __name__ == "__main__":
    unittest.main()
