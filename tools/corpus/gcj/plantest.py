"""Add test source sets to plan.json as MODULE#test."""
import json
import os
import pathlib
import sys

_HERE = str(pathlib.Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from mvn import G, Missing, REPO, bypath, classpath, eff, fetch, load_repo, stats  # noqa: E402

sys.setrecursionlimit(5000)
load_repo()
with open(G + "/plan.json", encoding="utf-8") as fh:
    plan = json.load(fh)
plan = {k: v for k, v in plan.items() if "#" not in k}
byga = {}
for m, p in plan.items():
    if "ga" in p:
        byga.setdefault(p["ga"], []).append(m)


def one(m):
    q = plan[m]
    t = next((x for x in ("src/test/java", "javatests") if os.path.isdir(f"{REPO}/{m}/{x}")), None)
    if not t or "error" in q:
        return None
    e = eff(bypath[os.path.realpath(f"{REPO}/{m}/pom.xml")])
    cp, miss = classpath(e, ("compile", "provided", "system", "runtime", "test"))
    L = ["@" + m]
    need = []
    for d in cp:
        ga = f"{d['g']}:{d['a']}:{d['v']}"
        if d["a"] == "grpc-gcp" and d["v"].endswith("SNAPSHOT"):
            d["v"] = "1.24.0"
            ga = ""
        if ga in byga:
            c = sorted(byga[ga], key=lambda x: len(os.path.commonprefix([x, m])))[-1]
            if d["cl"] in ("testlib", "tests") or d["type"] == "test-jar":
                L.append("@" + c + "#test")
                need.append(c)
            elif not d["cl"]:
                L.append("@" + c)
        elif d["type"] in ("jar", "bundle", "test-jar") and not d["v"].endswith("SNAPSHOT"):
            try:
                L.append(fetch(d["g"], d["a"], d["v"], "jar", d["cl"] or ("tests" if d["type"] == "test-jar" else "")))
            except Missing:
                miss.append(("jar", ga))
    plan[m + "#test"] = dict(
        ga="",
        src=t,
        cp=list(dict.fromkeys(L)),
        miss=miss,
        rel=q["rel"],
        relhow="test",
        files=sum(f.endswith(".java") for _, _, fs in os.walk(f"{REPO}/{m}/{t}") for f in fs),
        pp=q["pp"],
    )
    return need


todo = open(sys.argv[1], encoding="utf-8").read().split()
seen = set()
while todo:
    m = todo.pop()
    if m in seen:
        continue
    seen.add(m)
    r = one(m)
    print(m, plan.get(m + "#test", {}).get("files"), plan.get(m + "#test", {}).get("miss"), stats, flush=True)
    todo += r or []
with open(G + "/plan.json.t", "w", encoding="utf-8") as fh:
    json.dump(plan, fh, indent=1)
os.rename(G + "/plan.json.t", G + "/plan.json")
