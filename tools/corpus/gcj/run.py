"""run.py EXE OUT.jsonl [--rels pom,17] [--only file] [--jobs N]: compile modules in dependency order; javac reference, then redeye; compare.
RELS: comma list; 'pom' means the module's own release. Options: --rdrels, --g, --reps, --rd8, --nogp, --norefjar."""
import argparse
import concurrent.futures as cf
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import zipfile

_HERE = str(pathlib.Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from common import check_gp_cp_limit, detect_java_home, gcj_dir, quote_argfile_arg, repo_dir, timed_run, write_cp_argfile, write_files_argfile  # noqa: E402

G = str(gcj_dir())
REPO = str(repo_dir())
J = str(detect_java_home())
ap = argparse.ArgumentParser()
ap.add_argument("exe")
ap.add_argument("out")
ap.add_argument("--rels", default="pom,17")
ap.add_argument("--rdrels", default="")
ap.add_argument("--only")
ap.add_argument("--jobs", type=int, default=1)
ap.add_argument("--g", action="store_true")
ap.add_argument("--reps", type=int, default=1)
ap.add_argument("--rd8", action="store_true")
ap.add_argument("--nogp", action="store_true")
ap.add_argument("--norefjar", action="store_true")
A = ap.parse_args()
EXE = os.path.abspath(A.exe)
plan = json.load(open(G + "/plan.json", encoding="utf-8"))
W = f"{G}/out/{os.path.basename(A.out)}"
MJ = G + "/modjars"
GEN = G + "/gen"
DIF = f"{G}/diffs/{os.path.basename(A.out)}"
only = [l.strip() for l in open(A.only, encoding="utf-8") if l.strip()] if A.only else list(plan)
done = set()
if os.path.exists(A.out):
    done = {json.loads(l)["m"] for l in open(A.out, encoding="utf-8")}
nm = lambda m: m.replace("/", "__")
rb = lambda p: open(p, "rb").read()
MJ2 = G + "/modjars17"


def timed(cmd, cwd):
    rc, err, out, stats = timed_run(cmd, cwd=cwd, java_home=pathlib.Path(J))
    return rc, err, stats, out


def tree(d):
    return {os.path.relpath(os.path.join(a, f), d): os.path.join(a, f) for a, _, fs in os.walk(d) for f in fs}


def jar(m):
    a = f"{MJ}/{nm(m)}.jar"
    b = f"{MJ2}/{nm(m)}.jar"
    return b if A.rels == "17" and not os.path.exists(a) and os.path.exists(b) else a


def deps(m):
    return [x[1:] for x in plan[m].get("cp", []) + plan[m].get("pp", []) if x[0] == "@"]


def javac(o, rel, cp_arg, files, d, extra=()):
    return [J + "/bin/javac", "-nowarn", "-proc:none"] + (["-g"] if A.g else []) + ["--release", str(rel), cp_arg, "-d", d, *extra, "@" + files]


def gen(m, p, srcs, cp, cp_arg, o):
    """Sources that annotation processors make (AutoValue): javac -proc:only."""
    d = f"{GEN}/{nm(m)}"
    if os.path.isdir(d):
        return d
    if not any(b"auto.value" in rb(x) or b"auto.service" in rb(x) or b"openjdk.jmh" in rb(x) for x in srcs):
        return None
    pp = [jar(x[1:]) if x[0] == "@" else x for x in p["pp"]]
    if not pp:
        for x in cp.split(":"):
            try:
                if "META-INF/services/javax.annotation.processing.Processor" in zipfile.ZipFile(x).namelist():
                    pp = cp.split(":")
                    break
            except Exception:
                pass
    if not pp:
        return None
    t = o + "/gen"
    os.makedirs(t)
    pp_arg = write_files_argfile(o + "/pp.arg", ["-processorpath", quote_argfile_arg(":".join(pp))])
    r = subprocess.run(
        [J + "/bin/javac", "-nowarn", "-proc:only", "--release", str(max(p["rel"], 8)), cp_arg, pp_arg, "-s", t, "-d", t, "@" + o + "/files"],
        capture_output=True,
        text=True,
    )
    os.makedirs(f"{G}/logs", exist_ok=True)
    with open(f"{G}/logs/gen.{nm(m)}", "w", encoding="utf-8") as fh:
        fh.write(r.stderr)
    if r.returncode:
        return t
    os.makedirs(GEN, exist_ok=True)
    shutil.move(t, d)
    return d


def one(m, rels=None, rdrels=None):
    rels = rels or A.rels
    rdrels = rdrels or A.rdrels
    p = plan[m]
    R = dict(m=m, files=p.get("files"), rel=p.get("rel"))
    o = f"{W}/{nm(m)}"
    shutil.rmtree(o, ignore_errors=True)
    if "error" in p:
        R["skip"] = p["error"]
        return R
    if m in ("java-chronicle/proto-google-cloud-chronicle-v1", "java-backstory/proto-google-cloud-backstory"):
        R["skip"] = "damaged checkout"
        return R
    miss = [d for d in deps(m) if not os.path.exists(jar(d))]
    if miss or p["miss"]:
        R["missing"] = miss + p["miss"]
    os.makedirs(o)
    srcs = sorted(
        os.path.join(a, f)
        for a, _, fs in os.walk(f'{REPO}/{m}/{p["src"]}')
        for f in fs
        if (f.endswith(".java") and f != "module-info.java")
    )
    cp = ":".join(jar(x[1:]) if x[0] == "@" else x for x in p["cp"]) or o
    cp_arg = write_cp_argfile(o + "/cp.arg", cp)
    w = lambda: open(o + "/files", "w", encoding="utf-8").write("\n".join(srcs))
    w()
    g = gen(m, p, srcs, cp, cp_arg, o)
    if g:
        x = sorted(os.path.join(a, f) for a, _, fs in os.walk(g) for f in fs if f.endswith(".java"))
        R["generated"] = len(x)
        srcs += x
        w()
    R["files"] = len(srcs)
    R["bytes"] = sum(os.path.getsize(x) for x in srcs)
    R["runs"] = {}
    if not srcs:
        R["skip"] = "no sources"
        return R
    for rel in rels.split(","):
        r = p["rel"] if rel == "pom" else int(rel)
        tag = str(r)
        if tag in R["runs"]:
            continue
        d = o + "/ref"
        best = None
        for _ in range(A.reps):
            shutil.rmtree(d, ignore_errors=True)
            rc, err, t, _o = timed(javac(o, r, cp_arg, o + "/files", d), o)
            best = min(best, t, key=lambda x: x["s"]) if best else t
        q = R["runs"][tag] = dict(javac=best, rc=rc)
        if rc:
            q["err"] = [l.replace(REPO + "/" + m + "/", "")[:170] for l in err.splitlines() if "error" in l][:4]
            q["nerr"] = len(q["err"])
            continue
        J8 = f"{MJ if tag == str(p['rel']) else MJ2}/{nm(m)}.jar"
        ref = tree(d)
        q["classes"] = len(ref)
        if not os.path.exists(J8) and not (tag == "17" and os.path.exists(jar(m))):
            os.makedirs(os.path.dirname(J8), exist_ok=True)
            with zipfile.ZipFile(J8 + ".tmp", "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
                for k, f in sorted(ref.items()):
                    z.write(f, k)
            os.rename(J8 + ".tmp", J8)
        if rdrels and rel not in rdrels.split(","):
            continue
        b = o + "/rd"
        best = None
        for _ in range(A.reps if tag != "8" or A.rd8 else 0):
            shutil.rmtree(b, ignore_errors=True)
            rc, err, t, so = timed(
                [EXE, "--verbose", "-nowarn", "-proc:none"] + (["-g"] if A.g else []) + ["--release", str(r), cp_arg, "-d", b, "@" + o + "/files"],
                o,
            )
            best = min(best, t, key=lambda x: x["s"]) if best else t
        L = err.splitlines() if best else []
        tier = [l.split("tier=")[1] for l in L if l.startswith("[redeye] tier=") and "reason=" not in l]
        if not best:
            best = dict(s=0, cpu=0, rss=0, foot=0)
            L = []
            tier = ["skipped"]
            err = so = ""
            rc = 0
            os.makedirs(b, exist_ok=True)
        q["rd"] = dict(best, rc=rc, tier=",".join(tier), why=[l.replace(REPO + "/", "") for l in L if "-> Normal" in l][:400])
        os.makedirs(G + "/logs", exist_ok=True)
        with open(f"{G}/logs/{os.path.basename(A.out)}.{nm(m)}.{tag}", "w", encoding="utf-8") as fh:
            fh.write((err + "\n" + so)[:3000000])
        q["refused"] = []
        if q["rd"]["tier"].startswith("Hottest+") or (tag == "8" and not A.nogp):
            g8 = o + "/gp"
            shutil.rmtree(g8, ignore_errors=True)
            rl = [os.path.relpath(x, G) for x in srcs]
            # External gp-f has no verified @argfile support; cp is a single argv element.
            gp_exe = os.environ.get("GP", G + "/gp-f")
            check_gp_cp_limit(cp, gp_exe)
            grc, gerr, gt, gso = timed([gp_exe, J, cp, str(r), g8] + rl, G)
            RF = [re.match(r"REFUSED (.*?\.java): (.*)", l) for l in (gso + gerr).splitlines()]
            q["refused"] = [(x[1].replace("repo/" + m + "/", ""), x[2]) for x in RF if x]
            q["gp"] = dict(
                gt,
                rc=grc,
                compiled=(gso + gerr).count("COMPILED "),
                other=[l[:200] for l in (gso + gerr).splitlines() if not re.match("COMPILED |REFUSED ", l)][:20],
            )
            gm = tree(g8)
            gd = [k for k in gm if k not in ref or rb(gm[k]) != rb(ref[k])]
            q["gp"]["classes"] = len(gm)
            q["gp"]["differ"] = len(gd)
            q["gp"]["dif"] = gd[:3000]
            for k in gd[:40]:
                for s, f in (("ref", ref.get(k)), ("rd", gm[k])):
                    if f:
                        z = f"{DIF}/gp{tag}/{nm(m)}/{s}/{k}"
                        os.makedirs(os.path.dirname(z), exist_ok=True)
                        shutil.copy(f, z)
        mine = tree(b) if q["rd"]["tier"] != "skipped" else ref
        dif = [k for k in ref if k not in mine or rb(ref[k]) != rb(mine[k])]
        q["differ"] = len(dif)
        q["absent"] = sum(k not in mine for k in ref)
        q["extra"] = len([k for k in mine if k not in ref])
        q["dif"] = dif[:3000]
        for k in dif[:40]:
            if k in mine:
                for s, f in (("ref", ref[k]), ("rd", mine[k])):
                    z = f"{DIF}/{tag}/{nm(m)}/{s}/{k}"
                    os.makedirs(os.path.dirname(z), exist_ok=True)
                    shutil.copy(f, z)
    if not R.get("keep"):
        shutil.rmtree(o, ignore_errors=True)
    return R


order = []
seen = set()


def visit(m):
    if m in seen or m not in plan:
        return
    seen.add(m)
    for d in sorted(deps(m)):
        visit(d)
    order.append(m)


for m in only:
    visit(m)
ch = set(only)
lock = threading.Lock()
fut = {}


def jaronly(m):
    if os.path.exists(jar(m)):
        return None
    r = one(m, "17" if A.rels == "17" else "pom", "none")
    x = r.get("runs", {})
    print("  dep", m, r.get("skip") or r.get("missing") or "", [(k, v["rc"], v["javac"]["s"], v.get("err")) for k, v in x.items()], flush=True)


def job(m):
    for d in deps(m):
        if d in fut:
            fut[d].result()
    if m not in ch:
        return jaronly(m)
    if m in done:
        return
    try:
        r = one(m)
    except Exception as e:
        r = dict(m=m, skip="exception " + repr(e))
    with lock:
        with open(A.out, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(r) + "\n")
        s = " | ".join(
            f"r{k} {v['classes']}cl javac {v['javac']['s']:.2f}s {v['javac']['rss']}M"
            + (
                f" rd {v['rd']['tier'] or 'NONE'} rc={v['rd']['rc']} {v['rd']['s']:.2f}s {v['rd']['rss']}M differ={v['differ']} absent={v['absent']} extra={v['extra']} {v['rd']['why'][:1]}"
                + (
                    f" [gp {v['gp']['compiled']}ok {len(v['refused'])}ref {v['gp']['classes']}cl differ={v['gp']['differ']} {v['gp']['s']:.1f}s]"
                    if "gp" in v
                    else ""
                )
                if "rd" in v
                else ""
            )
            if v["rc"] == 0
            else f"r{k} JAVAC FAILS {v['err'][:2]}"
            for k, v in r.get("runs", {}).items()
        )
        print(m, r.get("files"), r.get("skip") or "", r.get("missing") or "", s, flush=True)


with cf.ThreadPoolExecutor(A.jobs) as ex:
    for m in order:
        fut[m] = ex.submit(job, m)
for f in fut.values():
    f.result()
