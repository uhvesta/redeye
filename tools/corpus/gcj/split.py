"""split.py OUT.jsonl [TAG] [N]: refusals at a qualified name with whitespace between package and class, vs others."""
import collections
import json
import pathlib
import re
import sys

_HERE = str(pathlib.Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from common import gcj_dir, repo_dir  # noqa: E402

G = str(gcj_dir()) + "/"
REPO = str(repo_dir())
tag = sys.argv[2] if len(sys.argv) > 2 else "17"
c = collections.Counter()
o = []
for l in open(sys.argv[1], encoding="utf-8"):
    d = json.loads(l)
    for f, w in (
        d if "rel" in d and str(d["rel"]) == tag and "runs" not in d else d.get("runs", {}).get(tag, {})
    ).get("refused", []):
        p = (G + f) if f.startswith("gen") else f"{REPO}/{d['m']}/{f}"
        m = re.search(r" @(\d+)$", w)
        s = open(p, "rb").read()[int(m[1]) :][:400].decode("utf8", "replace") if m else ""
        k = bool(
            re.match(r"[a-z]\w*(\.[a-z]\w*)*(\s*\.\s*[a-z]\w*)*\s*\.\s*[A-Z]", s) and re.search(r"^[\w.]*\s", s)
        ) or bool(re.match(r"[\w.]+\(\s*[a-z]\w*(\.[a-z]\w*)*\s+\.\s*[A-Z]", s))
        c[k, re.sub(r" @\d+$", "", w)] += 1
        if not k:
            o.append((d["m"], f.split("/")[-1], w, re.sub(r"\s+", " ", s[:110])))
for k, n in c.most_common():
    print(n, "SPLIT" if k[0] else "other", k[1])
for x in o[: int(sys.argv[3]) if len(sys.argv) > 3 else 40]:
    print("  ", *x)
