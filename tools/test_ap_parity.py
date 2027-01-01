#!/usr/bin/env python3
"""Pure stdlib unit tests for tools/harness/ap_parity.py.

No javac, java, or redeye subprocesses are launched; all filesystem and
environment interactions use temporary directories and unittest.mock.
"""
from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import os
import signal
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

TOOLS_DIR = Path(__file__).resolve().parent
AP_PARITY_PATH = TOOLS_DIR / "harness" / "ap_parity.py"


def _load_ap_parity():
    spec = importlib.util.spec_from_file_location("ap_parity_under_test", str(AP_PARITY_PATH))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {AP_PARITY_PATH}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ap = _load_ap_parity()


def _make_fake_jdk(root: Path, java_version: str | None = "24.0.1", with_javac: bool = True) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    if with_javac:
        javac = root / "bin" / "javac"
        javac.parent.mkdir(parents=True, exist_ok=True)
        javac.write_text("#!/bin/sh\n", encoding="utf-8")
    if java_version is not None:
        (root / "release").write_text(f'JAVA_VERSION="{java_version}"\n', encoding="utf-8")
    return root


def _make_fake_jar(m2_root: Path, coord: str, content: bytes = b"jar") -> Path:
    p = m2_root / ap.coord_rel_path(coord)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(content)
    return p


class TestMavenSettingsAndRoots(unittest.TestCase):
    def test_expand_m2_expr(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "u"
            with mock.patch.object(ap, "HOME", fake_home), mock.patch.dict(
                os.environ, {"CUSTOM_DIR": "repo_x"}, clear=False
            ):
                os.environ.pop("UNSET_DIR", None)
                self.assertEqual(
                    ap._expand_m2_expr("  ${user.home}/${env.CUSTOM_DIR}/${env.UNSET_DIR}/m2  "),
                    f"{fake_home}/repo_x//m2",
                )

    def test_parse_m2_settings_missing_and_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "nope.xml"
            self.assertEqual(ap.parse_m2_settings(missing), (None, None))
            bad = Path(tmp) / "bad.xml"
            bad.write_text("<settings><unclosed>", encoding="utf-8")
            self.assertEqual(ap.parse_m2_settings(bad), (None, None))

    def test_parse_m2_settings_without_namespace(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "h"
            settings = Path(tmp) / "settings.xml"
            settings.write_text(
                """\
<settings>
  <localRepository>${user.home}/custom-m2</localRepository>
  <mirrors>
    <mirror>
      <id>ext</id>
      <url>https://ext.example/m2</url>
      <mirrorOf>external:*</mirrorOf>
    </mirror>
    <mirror>
      <id>empty</id>
      <url>   </url>
      <mirrorOf>central</mirrorOf>
    </mirror>
    <mirror>
      <id>cen</id>
      <url>https://central.example/m2/</url>
      <mirrorOf>foo, central</mirrorOf>
    </mirror>
  </mirrors>
</settings>
""",
                encoding="utf-8",
            )
            with mock.patch.object(ap, "HOME", fake_home):
                local_repo, mirror = ap.parse_m2_settings(settings)
            self.assertEqual(local_repo, fake_home / "custom-m2")
            self.assertEqual(mirror, "https://central.example/m2/")

    def test_parse_m2_settings_with_namespace_and_fallbacks(self):
        with tempfile.TemporaryDirectory() as tmp:
            settings = Path(tmp) / "settings.xml"
            settings.write_text(
                """\
<settings xmlns="http://maven.apache.org/SETTINGS/1.0.0">
  <localRepository>   </localRepository>
  <mirrors>
    <mirror>
      <id>ext</id>
      <url>https://fallback.example/m2</url>
      <mirrorOf>external:*</mirrorOf>
    </mirror>
  </mirrors>
</settings>
""",
                encoding="utf-8",
            )
            local_repo, mirror = ap.parse_m2_settings(settings)
            self.assertIsNone(local_repo)
            self.assertEqual(mirror, "https://fallback.example/m2")

            star = Path(tmp) / "star.xml"
            star.write_text(
                """\
<settings xmlns="http://maven.apache.org/SETTINGS/1.2.0">
  <mirrors>
    <mirror>
      <id>all</id>
      <url>https://all.example/m2</url>
      <mirrorOf>*</mirrorOf>
    </mirror>
  </mirrors>
</settings>
""",
                encoding="utf-8",
            )
            self.assertEqual(ap.parse_m2_settings(star), (None, "https://all.example/m2"))

    def test_parse_m2_settings_uses_maven_user_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            m2 = Path(tmp) / "mvn_home"
            m2.mkdir()
            (m2 / "settings.xml").write_text(
                "<settings><localRepository>" + str(m2 / "repo") + "</localRepository></settings>",
                encoding="utf-8",
            )
            with mock.patch.dict(os.environ, {"MAVEN_USER_HOME": str(m2)}, clear=False):
                local_repo, mirror = ap.parse_m2_settings(None)
            self.assertEqual(local_repo, m2 / "repo")
            self.assertIsNone(mirror)

    def test_jar_roots_order_and_dedup(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "h"
            override = Path(tmp) / "r1"
            m2_home = Path(tmp) / "m2"
            m2_home.mkdir()
            settings = m2_home / "settings.xml"
            # Duplicate override as <localRepository> to verify dedup preserves order.
            settings.write_text(
                f"<settings><localRepository>{override}</localRepository></settings>",
                encoding="utf-8",
            )
            with mock.patch.object(ap, "HOME", fake_home), mock.patch.dict(
                os.environ,
                {"REDEYE_M2_REPO": str(override), "MAVEN_USER_HOME": str(m2_home)},
                clear=False,
            ):
                roots = ap.jar_roots(settings)
            self.assertEqual(
                roots,
                [
                    override,
                    m2_home / "repository",
                    fake_home / ".cache/langserve-tools/m2",
                ],
            )

    def test_resolve_maven_mirror_precedence_and_slash(self):
        with tempfile.TemporaryDirectory() as tmp:
            settings = Path(tmp) / "settings.xml"
            settings.write_text(
                "<settings><mirrors><mirror><url>https://s.example/r</url><mirrorOf>central</mirrorOf></mirror></mirrors></settings>",
                encoding="utf-8",
            )
            no_settings = Path(tmp) / "none.xml"
            with mock.patch.dict(os.environ, {"MAVEN_BASE": "https://env.example/r"}, clear=False):
                self.assertEqual(
                    ap.resolve_maven_mirror(settings, override="https://ov.example/r"),
                    "https://ov.example/r/",
                )
                self.assertEqual(
                    ap.resolve_maven_mirror(settings, override="https://ov.example/r/"),
                    "https://ov.example/r/",
                )
                self.assertEqual(ap.resolve_maven_mirror(settings), "https://env.example/r/")
            env = dict(os.environ)
            env.pop("MAVEN_BASE", None)
            with mock.patch.dict(os.environ, env, clear=True):
                self.assertEqual(ap.resolve_maven_mirror(settings), "https://s.example/r/")
                self.assertEqual(ap.resolve_maven_mirror(no_settings), ap.DEFAULT_MAVEN_BASE)


class TestJdkDetection(unittest.TestCase):
    def test_jdk_major(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self.assertIsNone(ap._jdk_major(_make_fake_jdk(base / "no-rel", java_version=None)))
            self.assertEqual(ap._jdk_major(_make_fake_jdk(base / "j24", "24.0.1")), 24)
            self.assertEqual(ap._jdk_major(_make_fake_jdk(base / "j17", "17")), 17)
            self.assertEqual(ap._jdk_major(_make_fake_jdk(base / "j21ea", "21.0.5-ea")), 21)
            bad = _make_fake_jdk(base / "bad", java_version=None)
            (bad / "release").write_bytes(b'\xff\xfeIMPLEMENTOR="x"\n')
            self.assertIsNone(ap._jdk_major(bad))

    def test_detect_jdk_prefers_java_home_when_24(self):
        with tempfile.TemporaryDirectory() as tmp:
            j24 = _make_fake_jdk(Path(tmp) / "jdk24", "24")
            with mock.patch.dict(os.environ, {"JAVA_HOME": str(j24)}, clear=True), mock.patch.object(
                ap.glob, "glob", side_effect=AssertionError("should not glob when JAVA_HOME is JDK 24")
            ):
                self.assertEqual(ap.detect_jdk(), j24)

    def test_detect_jdk_prefers_discovered_24_over_other_java_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            j17 = _make_fake_jdk(Path(tmp) / "jdk17", "17.0.12")
            j24 = _make_fake_jdk(Path(tmp) / "jdk24", "24.0.1")
            j25 = _make_fake_jdk(Path(tmp) / "jdk25", "25")
            with mock.patch.dict(os.environ, {"JAVA_HOME": str(j17)}, clear=True), mock.patch.object(
                ap.glob, "glob", side_effect=[[str(j25), str(j24)], [], [], [], []]
            ):
                self.assertEqual(ap.detect_jdk(), j24)

    def test_detect_jdk_falls_back_to_non_24_java_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            j17 = _make_fake_jdk(Path(tmp) / "jdk17", "17.0.12")
            j21 = _make_fake_jdk(Path(tmp) / "jdk21", "21.0.5")
            with mock.patch.dict(os.environ, {"JAVA_HOME": str(j17)}, clear=True), mock.patch.object(
                ap.glob, "glob", side_effect=[[str(j21)], [], [], [], []]
            ):
                self.assertEqual(ap.detect_jdk(), j17)

    def test_detect_jdk_picks_newest_and_skips_invalid_or_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            j11 = _make_fake_jdk(base / "jdk11", "11.0.22")
            j21 = _make_fake_jdk(base / "jdk21", "21.0.5")
            j21_link = base / "jdk21-link"
            j21_link.symlink_to(j21)
            no_javac = _make_fake_jdk(base / "no-javac", "24", with_javac=False)
            no_rel = _make_fake_jdk(base / "no-rel", java_version=None)
            with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(
                ap.glob,
                "glob",
                side_effect=[[str(no_javac), str(no_rel), str(j11), str(j21), str(j21_link)], [], [], [], []],
            ):
                self.assertEqual(ap.detect_jdk(), j21)

    def test_detect_jdk_which_and_not_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            jdk = _make_fake_jdk(Path(tmp) / "alt-jdk", "17")
            with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(
                ap.glob, "glob", return_value=[]
            ), mock.patch.object(ap.shutil, "which", return_value=str(jdk / "bin" / "javac")):
                self.assertEqual(ap.detect_jdk(), jdk.resolve())

            with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(
                ap.glob, "glob", return_value=[]
            ), mock.patch.object(ap.shutil, "which", return_value=None):
                self.assertEqual(ap.detect_jdk(), Path("javac-not-found"))

    def test_default_redeye_bin(self):
        with mock.patch.dict(os.environ, {"REDEYE_BIN": "/mock/bin/redeye"}, clear=False):
            self.assertEqual(ap.default_redeye_bin(), Path("/mock/bin/redeye"))
        env = dict(os.environ)
        env.pop("REDEYE_BIN", None)
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertEqual(ap.default_redeye_bin(), ap.TOOLS.parent / "build/redeye")


class TestJarResolutionAndFixtures(unittest.TestCase):
    def test_coord_rel_path(self):
        self.assertEqual(
            ap.coord_rel_path("com.google.guava:guava:33.3.1-jre"),
            "com/google/guava/guava/33.3.1-jre/guava-33.3.1-jre.jar",
        )
        with self.assertRaises(ValueError):
            ap.coord_rel_path("bad:coord")

    def test_find_jar_roots_gradle_fetch_and_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            r1 = Path(tmp) / "r1"
            r2 = Path(tmp) / "r2"
            gradle = Path(tmp) / "gradle"
            coord = "org.example:demo:1.2.3"
            j1 = _make_fake_jar(r1, coord, b"one")
            j2 = _make_fake_jar(r2, coord, b"two")
            with mock.patch.object(ap, "GRADLE_ROOT", gradle):
                self.assertEqual(ap.find_jar(coord, [r1, r2], "https://m.example/"), j1)
                self.assertEqual(ap.find_jar(coord, [r2], "https://m.example/"), j2)

                empty_root = Path(tmp) / "empty"
                empty_root.mkdir()
                g_jar = gradle / "org.example" / "demo" / "1.2.3" / "deadbeef" / "demo-1.2.3.jar"
                g_jar.parent.mkdir(parents=True, exist_ok=True)
                g_jar.write_bytes(b"gradle")
                self.assertEqual(ap.find_jar(coord, [empty_root], "https://m.example/"), g_jar)

                missing_coord = "org.example:missing:0.1"
                self.assertIsNone(ap.find_jar(missing_coord, [empty_root], "https://m.example/", fetch=False))

                fake_resp = mock.MagicMock()
                fake_resp.__enter__.return_value.read.return_value = b"downloaded"
                with mock.patch.object(ap.urllib.request, "urlopen", return_value=fake_resp) as m_open:
                    dst = ap.find_jar(missing_coord, [empty_root], "https://m.example/", fetch=True)
                self.assertEqual(dst, empty_root / ap.coord_rel_path(missing_coord))
                self.assertEqual(dst.read_bytes(), b"downloaded")
                self.assertFalse(dst.with_suffix(".jar.part").exists())
                m_open.assert_called_once_with(
                    "https://m.example/" + ap.coord_rel_path(missing_coord), timeout=60
                )

                err_coord = "org.example:fail:0.2"
                with mock.patch.object(
                    ap.urllib.request, "urlopen", side_effect=urllib.error.URLError("offline")
                ):
                    with self.assertRaises(RuntimeError) as ctx:
                        ap.find_jar(err_coord, [empty_root], "https://m.example/", fetch=True)
                self.assertIn(err_coord, str(ctx.exception))
                part = (empty_root / ap.coord_rel_path(err_coord)).with_suffix(".jar.part")
                self.assertFalse(part.exists())

    def test_builtin_specs_integrity(self):
        expected = {"autovalue", "immutables", "vavr-match", "spring-boot-config", "jmh", "dagger"}
        self.assertEqual(set(ap.SPECS.keys()), expected)
        for name, spec in ap.SPECS.items():
            self.assertEqual(name, spec.name)
            self.assertTrue(spec.description)
            self.assertTrue(spec.processors)
            self.assertGreater(spec.release, 0)
            self.assertTrue(spec.sources)
            all_coords = spec.ap_coords + spec.cp_coords
            all_gas = {c.rpartition(":")[0] for c in all_coords}
            for coord in all_coords:
                parts = coord.split(":")
                self.assertEqual(len(parts), 3, f"bad coord {coord} in {name}")
                self.assertTrue(all(parts), f"empty coord component {coord} in {name}")
            for ga, alts in spec.alt_coords.items():
                self.assertIn(ga, all_gas, f"alt_coords key {ga} not used in {name}")
                self.assertTrue(alts)
            for rel, body in spec.sources.items():
                self.assertTrue(rel.endswith(".java"), f"non-java source {rel} in {name}")
                self.assertTrue(body.strip(), f"empty source {rel} in {name}")
            if spec.main_class:
                self.assertIn(spec.main_class.replace(".", "/") + ".java", spec.sources)

        # Verify fixture additions introduced alongside JDK 24 preference.
        self.assertIn("io/vavr/Tuple1.java", ap.SPECS["vavr-match"].sources)
        self.assertIn("io/vavr/API.java", ap.SPECS["vavr-match"].sources)
        dagger_gas = {c.rpartition(":")[0] for c in ap.SPECS["dagger"].ap_coords}
        for needed in (
            "com.google.code.findbugs:jsr305",
            "com.google.devtools.ksp:symbol-processing-api",
            "com.google.googlejavaformat:google-java-format",
            "com.squareup:kotlinpoet",
            "net.ltgt.gradle.incap:incap",
            "org.jetbrains.kotlin:kotlin-stdlib",
        ):
            self.assertIn(needed, dagger_gas)

    def test_resolve_spec_jars_exact_alt_missing_dedup_and_fetch(self):
        spec = ap.ApSpec(
            name="demo",
            description="demo spec",
            ap_coords=("g:proc:1.0", "g:shared:2.0"),
            cp_coords=("g:shared:2.0", "g:api:3.0"),
            processors=("g.Proc",),
            release=17,
            sources={"Main.java": "class Main {}"},
            alt_coords={"g:api": ("2.9", "2.8")},
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "m2"
            gradle = Path(tmp) / "gradle"
            proc = _make_fake_jar(root, "g:proc:1.0")
            api_alt = _make_fake_jar(root, "g:api:2.8")
            with mock.patch.object(ap, "GRADLE_ROOT", gradle):
                ap_p, cp_p, missing = ap.resolve_spec_jars(spec, [root], "https://m.example/", fetch=False)
            self.assertEqual(ap_p, [proc])
            self.assertEqual(cp_p, [api_alt])
            # g:shared:2.0 is in both ap_coords and cp_coords but reported once.
            self.assertEqual(missing, ["g:shared:2.0"])

            fetched = root / ap.coord_rel_path("g:shared:2.0")
            with mock.patch.object(ap, "GRADLE_ROOT", gradle), mock.patch.object(
                ap, "find_jar", side_effect=lambda c, r, m, fetch=False: fetched if fetch else None
            ) as m_find:
                ap_p, cp_p, missing = ap.resolve_spec_jars(spec, [root], "https://m.example/", fetch=True)
            self.assertEqual(missing, [])
            self.assertEqual(ap_p, [fetched, fetched])
            self.assertEqual(cp_p, [fetched, fetched])
            self.assertTrue(any(call.kwargs.get("fetch") is True for call in m_find.call_args_list))


class TestPureHelpersAndDiffing(unittest.TestCase):
    def test_quote_arg(self):
        self.assertEqual(ap.quote_arg("--release"), "--release")
        self.assertEqual(ap.quote_arg("a/b/c.java"), "a/b/c.java")
        self.assertEqual(ap.quote_arg("a b"), '"a b"')
        self.assertEqual(ap.quote_arg("a\tb"), '"a\tb"')
        self.assertEqual(ap.quote_arg("it's"), '"it\'s"')
        self.assertEqual(ap.quote_arg('say "hi"'), '"say \\"hi\\""')
        self.assertEqual(ap.quote_arg(r"c:\dir"), '"c:\\\\dir"')

    def test_parse_last_tier(self):
        self.assertEqual(ap.parse_last_tier(""), ("?", ""))
        self.assertEqual(ap.parse_last_tier("no tier here\n"), ("?", ""))
        self.assertEqual(ap.parse_last_tier("[redeye] tier=Hot"), ("Hot", ""))
        self.assertEqual(
            ap.parse_last_tier(
                "[redeye] tier=Hotish round=1\n"
                "some compiler note\n"
                "[redeye] tier=Fallback reason=unsupported_option  \n"
            ),
            ("Fallback", "reason=unsupported_option"),
        )
        self.assertEqual(
            ap.parse_last_tier(
                "[redeye] tier=Fallback initial\n"
                "[redeye] tier=Hottest recovered\n"
            ),
            ("Hottest", "recovered"),
        )

    def test_collect_hashes_and_diff_trees(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref = Path(tmp) / "ref"
            new = Path(tmp) / "new"
            self.assertEqual(ap.collect_hashes(ref, lambda _r: True), {})

            for root, files in (
                (
                    ref,
                    {
                        "a/Same.class": b"same",
                        "a/Diff.class": b"old",
                        "a/Miss.class": b"only-ref",
                        "META-INF/r.txt": b"res1",
                    },
                ),
                (
                    new,
                    {
                        "a/Same.class": b"same",
                        "a/Diff.class": b"new",
                        "a/Extra.class": b"only-new",
                        "META-INF/r.txt": b"res1",
                    },
                ),
            ):
                for rel, data in files.items():
                    p = root / rel
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_bytes(data)

            cls_diff = ap.diff_trees(ref, new, lambda r: r.endswith(".class"))
            self.assertFalse(cls_diff.ok)
            self.assertEqual(cls_diff.identical, 1)
            self.assertEqual(cls_diff.differing, ["a/Diff.class"])
            self.assertEqual(cls_diff.missing, ["a/Miss.class"])
            self.assertEqual(cls_diff.extra, ["a/Extra.class"])

            res_diff = ap.diff_trees(ref, new, lambda r: not r.endswith(".class"))
            self.assertTrue(res_diff.ok)
            self.assertEqual(res_diff.identical, 1)
            self.assertEqual(res_diff.differing, [])
            self.assertEqual(res_diff.missing, [])
            self.assertEqual(res_diff.extra, [])

    def test_build_common_args(self):
        s1, s2 = Path("src/A.java"), Path("src/B.java")
        out_c, out_g = Path("out/cls"), Path("out/gen")
        minimal = ap.build_common_args([s1], [], [], [], 17, out_c, out_g)
        self.assertEqual(
            minimal,
            ["--release", "17", "-encoding", "UTF-8", "-implicit:none", "-d", str(out_c), "-s", str(out_g), str(s1)],
        )
        full = ap.build_common_args(
            [s1, s2],
            [Path("a.jar"), Path("b.jar")],
            [Path("p1.jar"), Path("p2.jar")],
            ["com.a.P1", "com.b.P2"],
            21,
            out_c,
            out_g,
        )
        self.assertIn("-cp", full)
        self.assertEqual(full[full.index("-cp") + 1], os.pathsep.join(["a.jar", "b.jar"]))
        self.assertEqual(full[full.index("-processorpath") + 1], os.pathsep.join(["p1.jar", "p2.jar"]))
        self.assertEqual(full[full.index("-processor") + 1], "com.a.P1,com.b.P2")
        self.assertEqual(full[-2:], [str(s1), str(s2)])

    def test_kill_process_tree(self):
        proc = mock.MagicMock()
        proc.pid = 4321
        with mock.patch.object(ap.os, "name", "posix"), mock.patch.object(
            ap.os, "getpgid", return_value=4321, create=True
        ), mock.patch.object(ap.os, "killpg", create=True) as m_killpg:
            ap.kill_process_tree(proc)
        m_killpg.assert_called_once_with(4321, signal.SIGKILL)
        proc.kill.assert_not_called()

        proc2 = mock.MagicMock()
        proc2.pid = 9999
        with mock.patch.object(ap.os, "name", "posix"), mock.patch.object(
            ap.os, "getpgid", side_effect=ProcessLookupError, create=True
        ):
            ap.kill_process_tree(proc2)
        proc2.kill.assert_called_once()

        proc3 = mock.MagicMock()
        proc3.kill.side_effect = OSError("already gone")
        with mock.patch.object(ap.os, "name", "nt"):
            ap.kill_process_tree(proc3)
        proc3.kill.assert_called_once()


class TestRunCaseAndReporting(unittest.TestCase):
    def _compile_result(
        self,
        work: Path,
        tag: str,
        *,
        ok: bool = True,
        rc: int = 0,
        tier: str = "Hot",
        detail: str = "",
        stderr: str = "",
        files: dict[str, bytes] | None = None,
        gensrc: dict[str, bytes] | None = None,
    ):
        base = work / tag
        cls_dir = base / "classes"
        gen_dir = base / "gensrc"
        cls_dir.mkdir(parents=True, exist_ok=True)
        gen_dir.mkdir(parents=True, exist_ok=True)
        for rel, data in (files or {}).items():
            p = cls_dir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        for rel, data in (gensrc or {}).items():
            p = gen_dir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        return ap.CompileResult(ok, rc, tier, detail, 12.34, "", stderr, cls_dir, gen_dir)

    def _ns(self, **overrides):
        defaults = dict(jdk=Path("/mock/jdk"), redeye=Path("/mock/redeye"), control=False, verify=False, timeout=10.0)
        defaults.update(overrides)
        return argparse.Namespace(**defaults)

    def test_run_case_statuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            ref = self._compile_result(
                work, "ref", tier="javac", files={"A.class": b"1", "m.json": b"x"}, gensrc={"A.java": b"s"}
            )
            same = self._compile_result(
                work, "same", tier="Hotish", files={"A.class": b"1", "m.json": b"x"}, gensrc={"A.java": b"s"}
            )
            with mock.patch.object(ap, "run_javac", return_value=ref), mock.patch.object(
                ap, "run_redeye_cli", return_value=same
            ):
                res = ap.run_case("c1", "cli", [], [], [], [], 17, "A", self._ns(), work)
            self.assertEqual(res.status, "PASS")
            self.assertEqual(res.tier, "Hotish")
            self.assertEqual(res.javac_ms, 12.3)
            self.assertTrue(res.classes.ok and res.resources.ok and res.gensrc.ok)

            # Worker dispatch + FALLBACK tier.
            fb = self._compile_result(
                work, "fb", tier="Fallback", detail="reason=x", files={"A.class": b"1", "m.json": b"x"}, gensrc={"A.java": b"s"}
            )
            with mock.patch.object(ap, "run_javac", return_value=ref), mock.patch.object(
                ap, "run_redeye_worker", return_value=fb
            ) as m_worker:
                res = ap.run_case("c2", "worker", [], [], [], [], 17, "", self._ns(), work)
            m_worker.assert_called_once()
            self.assertEqual(res.status, "FALLBACK")
            self.assertIn("tier=Fallback", res.detail)

            # Control mode skips native tier requirement.
            with mock.patch.object(ap, "run_javac", side_effect=[ref, fb]):
                res = ap.run_case("c3", "cli", [], [], [], [], 17, "", self._ns(control=True), work)
            self.assertEqual(res.status, "PASS")
            self.assertEqual(res.tier, "control")

            # COMPILE_ERROR.
            err = self._compile_result(work, "err", ok=False, rc=1, tier="?", stderr="boom")
            with mock.patch.object(ap, "run_javac", return_value=ref), mock.patch.object(
                ap, "run_redeye_cli", return_value=err
            ):
                res = ap.run_case("c4", "cli", [], [], [], [], 17, "", self._ns(), work)
            self.assertEqual(res.status, "COMPILE_ERROR")
            self.assertIn("boom", res.detail)

            # DIFF across classes, resources, and gensrc.
            diff_new = self._compile_result(
                work,
                "diff",
                tier="Hottest",
                files={"A.class": b"2", "B.class": b"x"},
                gensrc={"A.java": b"s2"},
            )
            with mock.patch.object(ap, "run_javac", return_value=ref), mock.patch.object(
                ap, "run_redeye_cli", return_value=diff_new
            ):
                res = ap.run_case("c5", "cli", [], [], [], [], 17, "", self._ns(), work)
            self.assertEqual(res.status, "DIFF")
            self.assertIn("classes(diff=1,miss=0,extra=1)", res.detail)
            self.assertIn("res(diff=0,miss=1,extra=0)", res.detail)
            self.assertIn("gensrc(diff=1,miss=0,extra=0)", res.detail)

            # VERIFY_DIFF.
            with mock.patch.object(ap, "run_javac", return_value=ref), mock.patch.object(
                ap, "run_redeye_cli", return_value=same
            ), mock.patch.object(ap, "run_verify", side_effect=[(0, "ok\n", ""), (1, "bad\n", "err")]):
                res = ap.run_case("c6", "cli", [], [], [], [], 17, "A", self._ns(verify=True), work)
            self.assertEqual(res.status, "VERIFY_DIFF")
            self.assertIn("javac(0)='ok'", res.detail)
            self.assertIn("redeye(1)='bad'", res.detail)

    def test_cmd_list_formatting(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "m2"
            gradle = Path(tmp) / "gradle"
            for c in ap.SPECS["immutables"].ap_coords + ap.SPECS["immutables"].cp_coords:
                _make_fake_jar(root, c)
            buf = io.StringIO()
            with mock.patch.object(ap, "GRADLE_ROOT", gradle), mock.patch.object(
                ap, "detect_jdk", return_value=Path("/mock/jdk24")
            ), contextlib.redirect_stdout(buf):
                rc = ap.cmd_list([root], "https://mirror.example/m2/")
            self.assertEqual(rc, 0)
            out = buf.getvalue()
            self.assertIn("jar-roots:", out)
            self.assertIn("maven-mirror: https://mirror.example/m2/", out)
            self.assertIn("detected-jdk: /mock/jdk24", out)
            self.assertIn("immutables", out)
            self.assertIn("CACHED", out)
            self.assertIn("MISSING(", out)
            self.assertIn("alt_vers:", out)
            self.assertIn("missing:", out)
            self.assertIn("note:", out)

    def _fake_version_proc(self, ver_text: str):
        return mock.MagicMock(stderr=ver_text, stdout="", returncode=0)

    def test_main_cli_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            jdk = _make_fake_jdk(Path(tmp) / "jdk", "24")
            redeye = Path(tmp) / "redeye"
            redeye.write_text("#!/bin/sh\n", encoding="utf-8")

            # Missing javac.
            with mock.patch.object(sys, "argv", ["ap_parity.py", "--jdk", str(Path(tmp) / "nojdk")]):
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    self.assertEqual(ap.main(), 2)
                self.assertIn("javac not found", err.getvalue())

            # Wrong JDK without --allow-any-jdk.
            with mock.patch.object(sys, "argv", ["ap_parity.py", "--jdk", str(jdk), "--control"]), mock.patch.object(
                ap.subprocess, "run", return_value=self._fake_version_proc('java version "17.0.12"\n')
            ):
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    self.assertEqual(ap.main(), 2)
                self.assertIn("JDK 24", err.getvalue())

            # Missing redeye binary without --control.
            with mock.patch.object(
                sys, "argv", ["ap_parity.py", "--jdk", str(jdk), "--redeye", str(Path(tmp) / "missing-redeye")]
            ), mock.patch.object(
                ap.subprocess, "run", return_value=self._fake_version_proc('java version "24.0.1"\n')
            ):
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    self.assertEqual(ap.main(), 2)
                self.assertIn("no redeye binary", err.getvalue())

            # Unknown AP spec.
            with mock.patch.object(
                sys, "argv", ["ap_parity.py", "--jdk", str(jdk), "--control", "--only", "no-such-spec"]
            ), mock.patch.object(
                ap.subprocess, "run", return_value=self._fake_version_proc('java version "24.0.1"\n')
            ):
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    self.assertEqual(ap.main(), 2)
                self.assertIn("unknown AP specs", err.getvalue())

            # Missing --sources directory.
            with mock.patch.object(
                sys,
                "argv",
                ["ap_parity.py", "--jdk", str(jdk), "--control", "--sources", str(Path(tmp) / "nosrc")],
            ), mock.patch.object(
                ap.subprocess, "run", return_value=self._fake_version_proc('java version "24.0.1"\n')
            ):
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    self.assertEqual(ap.main(), 2)
                self.assertIn("missing --sources dir", err.getvalue())

    def test_main_summary_json_and_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            jdk = _make_fake_jdk(base / "jdk", "24")
            redeye = base / "redeye"
            redeye.write_text("#!/bin/sh\n", encoding="utf-8")
            m2 = base / "m2"
            gradle = base / "gradle"
            json_out = base / "reports" / "out.json"
            work_dir = base / "work"

            pass_res = ap.CaseResult(
                name="immutables",
                mode="cli",
                status="PASS",
                tier="Hot",
                classes=ap.DiffReport(identical=3),
                gensrc=ap.DiffReport(identical=1),
                resources=ap.DiffReport(identical=0),
            )
            diff_res = ap.CaseResult(
                name="immutables",
                mode="worker",
                status="DIFF",
                tier="Hot",
                detail="classes(diff=1,miss=0,extra=0)",
                classes=ap.DiffReport(identical=2, differing=["A.class"]),
                gensrc=ap.DiffReport(identical=1),
                resources=ap.DiffReport(identical=0),
            )

            # SKIP without --strict-missing exits 0; with --strict-missing exits 1.
            for strict, expected_rc in ((False, 0), (True, 1)):
                argv = [
                    "ap_parity.py",
                    "--jdk", str(jdk),
                    "--allow-any-jdk",
                    "--control",
                    "--only", "immutables",
                    "--work", str(work_dir),
                ]
                if strict:
                    argv.append("--strict-missing")
                out = io.StringIO()
                with mock.patch.object(sys, "argv", argv), mock.patch.object(
                    ap, "GRADLE_ROOT", gradle
                ), mock.patch.object(
                    ap, "jar_roots", return_value=[m2]
                ), mock.patch.object(
                    ap.subprocess, "run", return_value=self._fake_version_proc('java version "21"\n')
                ), contextlib.redirect_stdout(out):
                    rc = ap.main()
                self.assertEqual(rc, expected_rc)
                self.assertIn("SKIP", out.getvalue())
                self.assertIn("missing JAR(s):", out.getvalue())

            # RuntimeError during resolve_spec_jars becomes SKIP.
            out = io.StringIO()
            with mock.patch.object(
                sys,
                "argv",
                ["ap_parity.py", "--jdk", str(jdk), "--control", "--only", "immutables", "--work", str(work_dir)],
            ), mock.patch.object(
                ap, "resolve_spec_jars", side_effect=RuntimeError("network down")
            ), mock.patch.object(
                ap.subprocess, "run", return_value=self._fake_version_proc('java version "24"\n')
            ), contextlib.redirect_stdout(out):
                self.assertEqual(ap.main(), 0)
            self.assertIn("network down", out.getvalue())

            # --mode both formats summary table + writes JSON + returns 1 on DIFF.
            out = io.StringIO()
            with mock.patch.object(
                sys,
                "argv",
                [
                    "ap_parity.py",
                    "--jdk", str(jdk),
                    "--redeye", str(redeye),
                    "--only", "immutables",
                    "--mode", "both",
                    "--work", str(work_dir),
                    "--json", str(json_out),
                ],
            ), mock.patch.object(
                ap, "resolve_spec_jars", return_value=([base / "a.jar"], [base / "b.jar"], [])
            ), mock.patch.object(
                ap, "run_case", side_effect=[pass_res, diff_res]
            ), mock.patch.object(
                ap.subprocess, "run", return_value=self._fake_version_proc('java version "24"\n')
            ), contextlib.redirect_stdout(out):
                rc = ap.main()
            self.assertEqual(rc, 1)
            text = out.getvalue()
            self.assertIn("3/ok", text)
            self.assertIn("2/DIFF", text)
            self.assertIn("1/ok", text)
            self.assertIn("case", text)
            data = json.loads(json_out.read_text(encoding="utf-8"))
            self.assertEqual(len(data), 2)
            self.assertEqual(data[0]["status"], "PASS")
            self.assertEqual(data[1]["classes"]["differing"], ["A.class"])

    def test_main_custom_sources_filters_module_info(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            jdk = _make_fake_jdk(base / "jdk", "24")
            src = base / "src"
            src.mkdir()
            (src / "module-info.java").write_text("module m {}\n", encoding="utf-8")
            main_java = src / "Main.java"
            main_java.write_text("class Main {}\n", encoding="utf-8")

            captured = {}

            def fake_run_case(name, mode, srcs, cp, ap_cp, procs, release, main_class, a, work_dir):
                captured["args"] = (name, mode, srcs, cp, ap_cp, procs, release, main_class)
                captured["work_dir"] = work_dir
                return ap.CaseResult(name=name, mode=mode, status="PASS", tier="control")

            out = io.StringIO()
            try:
                with mock.patch.object(
                    sys,
                    "argv",
                    [
                        "ap_parity.py",
                        "--jdk", str(jdk),
                        "--control",
                        "--sources", str(src),
                        "--cp", os.pathsep.join(["x.jar", "y.jar"]),
                        "--processorpath", "p.jar",
                        "--processor", " pkg.P1 , pkg.P2 , ",
                        "--release", "21",
                        "--main-class", "Main",
                        "--keep-tmp",
                    ],
                ), mock.patch.object(
                    ap, "run_case", side_effect=fake_run_case
                ), mock.patch.object(
                    ap.subprocess, "run", return_value=self._fake_version_proc('java version "24"\n')
                ), contextlib.redirect_stdout(out):
                    rc = ap.main()
                self.assertEqual(rc, 0)
                self.assertTrue(captured["work_dir"].is_dir())
            finally:
                if "work_dir" in captured:
                    ap.shutil.rmtree(captured["work_dir"], ignore_errors=True)
            self.assertEqual(
                captured["args"],
                ("custom", "cli", [main_java], [Path("x.jar"), Path("y.jar")], [Path("p.jar")], ["pkg.P1", "pkg.P2"], 21, "Main"),
            )
            self.assertIn("-", out.getvalue())

    def test_main_list_dispatches_to_cmd_list(self):
        with mock.patch.object(sys, "argv", ["ap_parity.py", "--list"]), mock.patch.object(
            ap, "cmd_list", return_value=0
        ) as m_list:
            self.assertEqual(ap.main(), 0)
        m_list.assert_called_once()


if __name__ == "__main__":
    unittest.main()
