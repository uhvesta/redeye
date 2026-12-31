"""mk.py MODULE NAME: write prof/NAME.cp and prof/NAME.files."""
import json
import os
import pathlib
import sys

_HERE = str(pathlib.Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from common import gcj_dir, repo_dir  # noqa: E402

G = str(gcj_dir())
REPO = str(repo_dir())
m, n = sys.argv[1:3]
with open(G + "/plan.json", encoding="utf-8") as fh:
    p = json.load(fh)[m]
prof_dir = pathlib.Path(G) / "prof"
prof_dir.mkdir(parents=True, exist_ok=True)
(prof_dir / f"{n}.cp").write_text(
    ":".join(G + "/modjars/" + x[1:].replace("/", "__") + ".jar" if x[0] == "@" else x for x in p["cp"]),
    encoding="utf-8",
)
L = sorted(
    os.path.join(a, f) for a, _, fs in os.walk(f"{REPO}/{m}/{p['src']}") for f in fs if f.endswith(".java")
) + sorted(
    os.path.join(a, f) for a, _, fs in os.walk(f"{G}/gen/{m.replace('/', '__')}") for f in fs if f.endswith(".java")
)
(prof_dir / f"{n}.files").write_text("\n".join(L) + ("\n" if L else ""), encoding="utf-8")
print(
    len(L),
    [x for x in p["cp"] if x[0] == "@" and not os.path.exists(G + "/modjars/" + x[1:].replace("/", "__") + ".jar")],
)
