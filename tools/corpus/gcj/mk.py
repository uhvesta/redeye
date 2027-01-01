"""mk.py MODULE NAME [RELEASE]: write prof/NAME.cp and prof/NAME.files.

Module jar resolution for ``@module`` classpath entries:
  - If ``MODJARS_DIR`` is set and non-empty, resolve strictly inside that
    directory (relative paths are interpreted relative to ``GCJ_DIR``).
  - Otherwise check ``<GCJ_DIR>/modjars/<name>.jar`` first, then fall back to
    ``<GCJ_DIR>/ref<RELEASE>/<name>.jar`` (default ``ref17``), and finally
    ``<GCJ_DIR>/modjars<RELEASE>/<name>.jar`` (default ``modjars17``).

Generated-source resolution checks ``<GCJ_DIR>/gen/<name>`` and falls back to
``<GCJ_DIR>/gen<RELEASE>/<name>`` (default ``gen17``).
"""
from __future__ import annotations

import json
import os
import pathlib
import sys

_HERE = str(pathlib.Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from common import gcj_dir, repo_dir  # noqa: E402


def _mod_name(module: str) -> str:
    return module.replace("/", "__")


def resolve_modjar(
    entry: str,
    g_dir: str | pathlib.Path,
    release: str = "17",
    modjars_dir: str | None = None,
) -> tuple[str, bool]:
    """Return (jar_path, exists) for an ``@module`` classpath entry."""
    jar_name = _mod_name(entry[1:]) + ".jar"
    g_path = pathlib.Path(g_dir)
    rel = str(release)

    if modjars_dir is None:
        env_override = os.environ.get("MODJARS_DIR")
        modjars_dir = env_override if env_override else None

    if modjars_dir is not None:
        base = pathlib.Path(modjars_dir)
        if not base.is_absolute():
            base = g_path / base
        candidate = base / jar_name
        return str(candidate), candidate.exists()

    candidates = [
        g_path / "modjars" / jar_name,
        g_path / f"ref{rel}" / jar_name,
        g_path / f"modjars{rel}" / jar_name,
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate), True
    return str(candidates[0]), False


def resolve_gen_dir(module: str, g_dir: str | pathlib.Path, release: str = "17") -> str:
    """Return generated-sources directory, checking gen/ then gen<release>/."""
    g_path = pathlib.Path(g_dir)
    name = _mod_name(module)
    primary = g_path / "gen" / name
    if primary.is_dir():
        return str(primary)
    fallback = g_path / f"gen{release}" / name
    if fallback.is_dir():
        return str(fallback)
    return str(primary)


def build_profile(
    module: str,
    name: str,
    g_dir: str | pathlib.Path | None = None,
    repo: str | pathlib.Path | None = None,
    release: str | None = None,
    modjars_dir: str | None = None,
) -> tuple[list[str], list[str]]:
    """Write ``prof/<name>.cp`` and ``prof/<name>.files`` and return ``(files, missing)``."""
    g_path = pathlib.Path(g_dir) if g_dir is not None else gcj_dir()
    repo_path = pathlib.Path(repo) if repo is not None else repo_dir()
    rel = str(release if release is not None else os.environ.get("GCJ_RELEASE", "17"))

    with open(g_path / "plan.json", encoding="utf-8") as fh:
        p = json.load(fh)[module]

    prof_dir = g_path / "prof"
    prof_dir.mkdir(parents=True, exist_ok=True)

    cp_parts: list[str] = []
    missing: list[str] = []
    for x in p["cp"]:
        if x.startswith("@"):
            jar_path, exists = resolve_modjar(x, g_path, release=rel, modjars_dir=modjars_dir)
            cp_parts.append(jar_path)
            if not exists:
                missing.append(x)
        else:
            cp_parts.append(x)

    (prof_dir / f"{name}.cp").write_text(":".join(cp_parts), encoding="utf-8")

    src_root = repo_path / module.split("#")[0] / p["src"]
    gen_root = resolve_gen_dir(module, g_path, release=rel)
    files = sorted(
        os.path.join(a, f)
        for a, _, fs in os.walk(src_root)
        for f in fs
        if f.endswith(".java") and f != "module-info.java"
    ) + sorted(
        os.path.join(a, f) for a, _, fs in os.walk(gen_root) for f in fs if f.endswith(".java")
    )
    (prof_dir / f"{name}.files").write_text("\n".join(files) + ("\n" if files else ""), encoding="utf-8")
    return files, missing


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) < 2:
        sys.stderr.write("usage: mk.py MODULE NAME [RELEASE]\n")
        return 2
    module, name = args[0], args[1]
    release = args[2] if len(args) > 2 else None
    files, missing = build_profile(module, name, release=release)
    print(len(files), missing)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
