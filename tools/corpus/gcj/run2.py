"""run2.py ref LIST [RELS] | run2.py rd EXE OUT.jsonl LIST [RELS] [GP]
ref: javac reference jars (dependencies too), kept in ref<REL>/, with CPU seconds and memory.
rd: redeye against them.
Can run through batch.sh, which holds a slot for LIMIT seconds at a time; exit code 7 = more to do."""
import atexit
import json
import os
import pathlib
import re
import shutil
import sys
import time
import zipfile

_HERE = str(pathlib.Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from common import check_gp_cp_limit, detect_java_home, empty_dir, gcj_dir, quote_argfile_arg, repo_dir, timed_run, write_cp_argfile, write_files_argfile  # noqa: E402

G = str(gcj_dir())
REPO = str(repo_dir())
J = str(detect_java_home())
NONE_DIR = str(empty_dir())
plan = None
nm = lambda m: m.replace("/", "__")
rb = lambda p: open(p, "rb").read()
T0 = time.time()
LIMIT = int(os.environ.get("LIMIT", "120"))
OUT = f"{G}/out/{os.getpid()}"
DAMAGED = (
    "java-chronicle/proto-google-cloud-chronicle-v1",
    "java-backstory/proto-google-cloud-backstory",
)


def _plan():
    global plan
    if plan is None:
        with open(G + "/plan.json", encoding="utf-8") as fh:
            plan = json.load(fh)
    return plan


def more():
    if time.time() - T0 > LIMIT:
        sys.exit(7)


def timed(cmd, cwd):
    return timed_run(cmd, cwd=cwd, java_home=pathlib.Path(J))


def tree(d):
    return {os.path.relpath(os.path.join(a, f), d): os.path.join(a, f) for a, _, fs in os.walk(d) for f in fs}


def deps(m):
    p = _plan()
    return [x[1:] for x in p[m].get("cp", []) + p[m].get("pp", []) if x[0] == "@"]


def jar(m, r):
    return f"{G}/ref{r}/{nm(m)}.jar"


def cpath(m, r):
    return ":".join(jar(x[1:], r) if x[0] == "@" else x for x in _plan()[m]["cp"]) or NONE_DIR


def sources(m, r):
    p = _plan()[m]
    L = sorted(
        os.path.join(a, f)
        for a, _, fs in os.walk(f"{REPO}/{m.split('#')[0]}/{p['src']}")
        for f in fs
        if f.endswith(".java") and f != "module-info.java"
    )
    if any(b"auto.value" in rb(x) or b"auto.service" in rb(x) or b"openjdk.jmh" in rb(x) for x in L):
        d = f"{G}/gen{r}/{nm(m)}"
        os.makedirs(f"{G}/gen{r}", exist_ok=True)
        if not os.path.isdir(d):
            t = OUT + "/gen"
            shutil.rmtree(t, ignore_errors=True)
            os.makedirs(t)
            files_arg = write_files_argfile(OUT + "/files", L)
            cp = cpath(m, r)
            cp_arg = write_cp_argfile(OUT + "/cp.arg", cp)
            pp = [jar(x[1:], r) if x[0] == "@" else x for x in p["pp"]] or cp.split(":")
            pp_arg = write_files_argfile(OUT + "/pp.arg", ["-processorpath", quote_argfile_arg(":".join(pp))])
            rc, e, _o, _t = timed(
                [J + "/bin/javac", "-nowarn", "-proc:only", "--release", str(r), cp_arg, pp_arg, "-s", t, "-d", t, files_arg],
                G,
            )
            os.makedirs(f"{G}/logs", exist_ok=True)
            with open(f"{G}/logs/gen.{nm(m)}", "w", encoding="utf-8") as fh:
                fh.write(e)
            if rc == 0:
                shutil.move(t, d)
            else:
                d = t
        L += sorted(os.path.join(a, f) for a, _, fs in os.walk(d) for f in fs if f.endswith(".java"))
    return L


def ref(m, r, asked=True):
    meta = f"{G}/ref{r}/{nm(m)}.json"
    if os.path.exists(meta):
        return json.load(open(meta, encoding="utf-8"))
    more()
    os.makedirs(f"{G}/ref{r}", exist_ok=True)
    pl = _plan()
    p = pl[m]
    q = dict(m=m, rel=r, ok=False)

    def end():
        with open(meta + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(q, fh)
        os.rename(meta + ".tmp", meta)
        print(
            "ref",
            r,
            m,
            q.get("skip") or "",
            q.get("files"),
            q.get("classes"),
            q.get("javac"),
            (q.get("missing") or "") if not q["ok"] else "",
            (q.get("err") or [""])[0],
            flush=True,
        )
        return q

    if "error" in p:
        q["skip"] = p["error"]
        return end()
    if m in DAMAGED:
        q["skip"] = "damaged checkout"
        return end()
    if p["rel"] > r:
        q["skip"] = f"pom asks for {p['rel']}"
        return end()
    miss = [d for d in deps(m) if d in pl and not ref(d, r, False)["ok"]]
    if miss or p["miss"]:
        q["missing"] = miss + p["miss"]
    L = sources(m, r)
    q["files"] = len(L)
    q["bytes"] = sum(os.path.getsize(x) for x in L)
    if not L:
        q["skip"] = "no sources"
        return end()
    d = OUT + "/ref"
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(OUT, exist_ok=True)
    F = f"{G}/ref{r}/{nm(m)}.files"
    with open(F, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
    cp_arg = write_cp_argfile(OUT + "/cp.arg", cpath(m, r))
    rc, e, _o, t = timed([J + "/bin/javac", "-nowarn", "-proc:none", "--release", str(r), cp_arg, "-d", d, "@" + F], G)
    q["javac"] = t
    if rc:
        q["err"] = [l.replace(REPO + "/" + m.split("#")[0] + "/", "")[:200] for l in e.splitlines() if "error" in l][:4]
        return end()
    T = tree(d)
    q["classes"] = len(T)
    with zipfile.ZipFile(jar(m, r) + ".tmp", "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for k, f in sorted(T.items()):
            z.write(f, k)
    os.rename(jar(m, r) + ".tmp", jar(m, r))
    shutil.rmtree(d, ignore_errors=True)
    q["ok"] = True
    return end()


def rd(exe, out, m, r, gp):
    q = ref(m, r)
    v = dict(m=m, rel=r, files=q.get("files"), bytes=q.get("bytes"), javac=q.get("javac"), classes=q.get("classes"))
    if not q["ok"]:
        v["skip"] = q.get("skip") or "javac fails: " + str(q.get("err"))
        return v
    F = f"{G}/ref{r}/{nm(m)}.files"
    b = OUT + "/rd"
    shutil.rmtree(b, ignore_errors=True)
    Z = zipfile.ZipFile(jar(m, r))
    names = Z.namelist()

    def cmp_dir(d, tag):
        M = tree(d)
        dif = [k for k in M if k not in Z.NameToInfo or rb(M[k]) != Z.read(k)]
        for k in dif[:40]:
            for s, data in (("ref", Z.read(k) if k in Z.NameToInfo else None), ("rd", rb(M[k]))):
                if data is not None:
                    z = f"{G}/diffs/{os.path.basename(out)}/{tag}{r}/{nm(m)}/{s}/{k}"
                    os.makedirs(os.path.dirname(z), exist_ok=True)
                    with open(z, "wb") as fh:
                        fh.write(data)
        return M, dif

    cp_arg = write_cp_argfile(OUT + "/cp.arg", cpath(m, r))
    rc, e, o, t = timed([exe, "--verbose", "-nowarn", "-proc:none", "--release", str(r), cp_arg, "-d", b, "@" + F], G)
    L = e.splitlines()
    tier = ",".join(l.split("tier=")[1] for l in L if l.startswith("[redeye] tier=") and "reason=" not in l)
    os.makedirs(f"{G}/logs", exist_ok=True)
    with open(f"{G}/logs/{os.path.basename(out)}.{nm(m)}.{r}", "w", encoding="utf-8") as fh:
        fh.write((e + "\n" + o)[:2000000])
    M, dif = cmp_dir(b, "")
    v.update(
        rd=t,
        rc=rc,
        tier=tier,
        why=[l.replace(REPO + "/", "")[:400] for l in L if "-> Normal" in l][:50],
        differ=len(dif),
        dif=dif[:3000],
        absent=sum(k not in M for k in names),
        refused=[],
    )
    if gp and tier != "Hottest":
        b = OUT + "/gp"
        shutil.rmtree(b, ignore_errors=True)
        S = [os.path.relpath(x, G) for x in open(F, encoding="utf-8").read().splitlines() if x.strip()]
        # External gp-f has no verified @argfile support; cp is a single argv element.
        cp = cpath(m, r)
        check_gp_cp_limit(cp, gp)
        rc, e, o, t = timed([gp, J, cp, str(r), b] + S, G)
        X = (o + e).splitlines()
        v["refused"] = [
            (x[1].replace("repo/" + m + "/", ""), x[2])
            for x in (re.match(r"REFUSED (.*?\.java): (.*)", l) for l in X)
            if x
        ]
        v["gpother"] = [l[:200] for l in X if l.strip() and not re.match("COMPILED |REFUSED ", l)][:20]
        M, dif = cmp_dir(b, "gp")
        v["gp"] = dict(t, rc=rc, compiled=sum(l.startswith("COMPILED ") for l in X), classes=len(M), differ=len(dif), dif=dif[:3000])
    for x in ("rd", "gp"):
        shutil.rmtree(OUT + "/" + x, ignore_errors=True)
    return v


if __name__ == "__main__":
    atexit.register(lambda: shutil.rmtree(OUT, ignore_errors=True))
    a = sys.argv[1:]
    os.makedirs(OUT, exist_ok=True)
    if a[0] == "ref":
        for r in (a[2] if len(a) > 2 else "17").split(","):
            for m in open(a[1], encoding="utf-8").read().split():
                ref(m, int(r))
    else:
        exe, out, lst = os.path.abspath(a[1]), a[2], a[3]
        rels = (a[4] if len(a) > 4 else "17").split(",")
        gp = os.path.abspath(a[5]) if len(a) > 5 else None
        done = {(d["m"], d["rel"]) for d in map(json.loads, open(out, encoding="utf-8"))} if os.path.exists(out) else set()
        for r in map(int, rels):
            for m in open(lst, encoding="utf-8").read().split():
                if (m, r) in done:
                    continue
                more()
                v = rd(exe, out, m, r, gp)
                with open(out, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(v) + "\n")
                print(
                    m,
                    r,
                    v.get("skip")
                    or f"{v['files']}f javac {v['javac']['cpu']}cpu {v['javac']['rss']}M | rd {v['tier'] or 'NONE'} rc={v['rc']} {v['rd']['cpu']}cpu {v['rd']['rss']}M differ={v['differ']}/{v['classes']} absent={v['absent']} refused={len(v['refused'])}",
                    flush=True,
                )
