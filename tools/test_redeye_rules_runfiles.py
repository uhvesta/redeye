#!/usr/bin/env python3
"""Stub unit tests for _manifest_unescape and _rloc_lookup in bazel/redeye_rules.bzl."""

from __future__ import annotations

import ast
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RULES_BZL = REPO_ROOT / "bazel" / "redeye_rules.bzl"


def _sh_quote(value: str) -> str:
    return "'" + value.replace("'", "'\\''") + "'"


def _extract_runner_template() -> str:
    source = RULES_BZL.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(RULES_BZL))
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "_redeye_java_test_impl":
            for stmt in node.body:
                if (
                    isinstance(stmt, ast.Assign)
                    and len(stmt.targets) == 1
                    and isinstance(stmt.targets[0], ast.Name)
                    and stmt.targets[0].id == "script"
                    and isinstance(stmt.value, ast.Call)
                    and isinstance(stmt.value.func, ast.Attribute)
                    and stmt.value.func.attr == "format"
                    and isinstance(stmt.value.func.value, ast.Constant)
                    and isinstance(stmt.value.func.value.value, str)
                ):
                    return stmt.value.func.value.value
    raise AssertionError("Could not find script template in _redeye_java_test_impl")


def _render_runner_script(
    rlocs: list[str],
    main_class: str = "demo.Main",
    expected_output: str = "",
) -> str:
    template = _extract_runner_template()
    return template.format(
        rloc_args=" ".join(_sh_quote(r) for r in rlocs),
        main_class=_sh_quote(main_class),
        expected=_sh_quote(expected_output),
    )


def _extract_lookup_preamble(rendered_script: str) -> str:
    marker = '\nCP=""\n'
    idx = rendered_script.index(marker)
    return rendered_script[:idx]


class TestRedeyeRulesRunfiles(unittest.TestCase):
    def setUp(self) -> None:
        self.rendered = _render_runner_script(
            ["_main/pkg/a.jar", "_main/dir with space/b\\c.jar"]
        )
        self.preamble = _extract_lookup_preamble(self.rendered)

    def _run_lookup(
        self,
        rloc: str,
        manifest_content: bytes | None = None,
        runfiles_dir: Path | None = None,
        extra_files: dict[str, bytes] | None = None,
    ) -> bytes:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            rf_dir = runfiles_dir if runfiles_dir is not None else tmp_path / "runfiles"
            if extra_files:
                for rel, data in extra_files.items():
                    target = rf_dir / rel
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)

            env = os.environ.copy()
            env["RUNFILES_DIR"] = str(rf_dir)
            env.pop("TEST_SRCDIR", None)
            if manifest_content is not None:
                manifest_path = tmp_path / "MANIFEST"
                manifest_path.write_bytes(manifest_content)
                env["RUNFILES_MANIFEST_FILE"] = str(manifest_path)
            else:
                env.pop("RUNFILES_MANIFEST_FILE", None)

            snippet = self.preamble + '\n_rloc_lookup "$1"\n'
            proc = subprocess.run(
                ["bash", "-c", snippet, "test_runner", rloc],
                env=env,
                capture_output=True,
                check=False,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"bash failed: stdout={proc.stdout!r} stderr={proc.stderr!r}",
            )
            return proc.stdout

    def _run_unescape(self, value: str) -> bytes:
        snippet = self.preamble + '\n_manifest_unescape "$1"\n'
        proc = subprocess.run(
            ["bash", "-c", snippet, "test_runner", value],
            capture_output=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"bash failed: stdout={proc.stdout!r} stderr={proc.stderr!r}",
        )
        return proc.stdout

    def test_rendered_script_passes_bash_syntax_check(self) -> None:
        proc = subprocess.run(
            ["bash", "-n"],
            input=self.rendered.encode("utf-8"),
            capture_output=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"bash -n failed: stderr={proc.stderr.decode('utf-8', errors='replace')}",
        )

    def test_unescape_sequences(self) -> None:
        cases = [
            (r"plain", b"plain"),
            (r"a\sb", b"a b"),
            (r"a\nb", b"a\nb"),
            (r"a\bb", b"a\\b"),
            (r"\bs", b"\\s"),
            (r"\bn", b"\\n"),
            (r"\bb", b"\\b"),
            (r"\b\b", b"\\\\"),
            (r"\s\n\b", b" \n\\"),
            (r"unknown\xesc", b"unknown\\xesc"),
            ("trailing\\", b"trailing\\"),
            ("trail\\n", b"trail\n"),
            ("", b""),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(self._run_unescape(raw), expected)

    def test_plain_manifest_lookup_does_not_unescape(self) -> None:
        manifest = (
            b"_main/plain.jar /abs/path/plain.jar\n"
            b"_main/lit\\s\\n\\b.jar /abs/lit\\s\\n\\b.jar\n"
            b"_main/spaceval.jar /abs/dir with space/x.jar\n"
        )
        self.assertEqual(
            self._run_lookup("_main/plain.jar", manifest),
            b"/abs/path/plain.jar",
        )
        self.assertEqual(
            self._run_lookup(r"_main/lit\s\n\b.jar", manifest),
            rb"/abs/lit\s\n\b.jar",
        )
        self.assertEqual(
            self._run_lookup("_main/spaceval.jar", manifest),
            b"/abs/dir with space/x.jar",
        )

    def test_leading_space_manifest_unescapes_key_and_value(self) -> None:
        manifest = (
            b" _main/pkg\\swith\\sspace/lib.jar /real\\sdir/a\\bb.jar\n"
            b" _main/nl\\nkey /real\\nval/x.jar\n"
            b" _main/bs\\skey /real\\bs\\bn\\bb/file.jar\n"
            b" _main/trail\\n /real/trail\\n\n"
            b" _main/empty \n"
            b" _main/unknown\\x /real/unknown\\x\n"
            b" _main/back\\ /real/back\\\n"
        )
        self.assertEqual(
            self._run_lookup("_main/pkg with space/lib.jar", manifest),
            b"/real dir/a\\b.jar",
        )
        self.assertEqual(
            self._run_lookup("_main/nl\nkey", manifest),
            b"/real\nval/x.jar",
        )
        self.assertEqual(
            self._run_lookup("_main/bs key", manifest),
            b"/real\\s\\n\\b/file.jar",
        )
        self.assertEqual(
            self._run_lookup("_main/trail\n", manifest),
            b"/real/trail\n",
        )
        self.assertEqual(
            self._run_lookup("_main/empty", manifest),
            b"",
        )
        self.assertEqual(
            self._run_lookup(r"_main/unknown\x", manifest),
            rb"/real/unknown\x",
        )
        self.assertEqual(
            self._run_lookup("_main/back\\", manifest),
            b"/real/back\\",
        )

    def test_crlf_and_no_trailing_newline_and_malformed_lines(self) -> None:
        manifest = (
            b"\n"
            b" \n"
            b"no_space_plain\r\n"
            b" no_space_escaped\r\n"
            b" _main/crlf\\s.jar /path/crlf\\s.jar\r\n"
            b" _main/last\\b.jar /path/last\\b.jar"
        )
        self.assertEqual(
            self._run_lookup("_main/crlf .jar", manifest),
            b"/path/crlf .jar",
        )
        self.assertEqual(
            self._run_lookup("_main/last\\.jar", manifest),
            b"/path/last\\.jar",
        )

    def test_runfiles_dir_precedence_and_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rf_dir = Path(tmp) / "runfiles"
            manifest = b"_main/a.jar /from/manifest.jar\n"
            # Runfiles dir hit takes precedence over manifest.
            got = self._run_lookup(
                "_main/a.jar",
                manifest_content=manifest,
                runfiles_dir=rf_dir,
                extra_files={"_main/a.jar": b"stub"},
            )
            self.assertEqual(got, str(rf_dir / "_main/a.jar").encode("utf-8"))
            # Missing entry falls back to ${RUNFILES_DIR}/${rloc}.
            got_missing = self._run_lookup(
                "_main/missing.jar",
                manifest_content=manifest,
                runfiles_dir=rf_dir,
            )
            self.assertEqual(
                got_missing,
                str(rf_dir / "_main/missing.jar").encode("utf-8"),
            )

    def test_end_to_end_runner_passes_unescaped_cp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            stub_bin = tmp_path / "java_home" / "bin"
            stub_bin.mkdir(parents=True)
            stub_java = stub_bin / "java"
            stub_java.write_text(
                "#!/usr/bin/env bash\nprintf '%s|%s|%s' \"$1\" \"$2\" \"$3\"\n",
                encoding="utf-8",
            )
            stub_java.chmod(stub_java.stat().st_mode | stat.S_IXUSR)

            manifest = tmp_path / "MANIFEST"
            manifest.write_text(
                " _main/a\\sjar.jar /opt/dir\\swith\\sspace/a\\bb.jar\n"
                "_main/b.jar /opt/plain/b.jar\n",
                encoding="utf-8",
            )

            expected = "-cp|/opt/dir with space/a\\b.jar:/opt/plain/b.jar|demo.Main"
            runner = tmp_path / "runner.sh"
            runner.write_text(
                _render_runner_script(
                    ["_main/a jar.jar", "_main/b.jar"],
                    main_class="demo.Main",
                    expected_output=expected,
                ),
                encoding="utf-8",
            )
            runner.chmod(runner.stat().st_mode | stat.S_IXUSR)

            env = os.environ.copy()
            env["JAVA_HOME"] = str(tmp_path / "java_home")
            env["RUNFILES_DIR"] = str(tmp_path / "nonexistent_runfiles")
            env["RUNFILES_MANIFEST_FILE"] = str(manifest)
            env.pop("TEST_SRCDIR", None)

            proc = subprocess.run(
                [str(runner)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"runner failed: stdout={proc.stdout!r} stderr={proc.stderr!r}",
            )
            self.assertEqual(proc.stdout, expected + "\n")


if __name__ == "__main__":
    unittest.main()
