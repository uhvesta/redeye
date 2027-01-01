"""red.py SRCFILE CPFILE OUTDIR REL MODE [SECS]: shrink one Java file while javac accepts it and redeye still goes wrong the same way.
MODE refuse:REGEX (gp says REFUSED ... REGEX) or differ:CLASSREGEX (class bytes differ); other sources of the module come from the class path."""
import hashlib
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

_HERE = str(pathlib.Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from common import check_gp_cp_limit, detect_java_home, empty_dir, gcj_dir, write_cp_argfile  # noqa: E402

G = str(gcj_dir())
J = str(detect_java_home())
src, cpf, out, rel, mode = sys.argv[1:6]
lim = time.time() + (int(sys.argv[6]) if len(sys.argv) > 6 else 400)
cp = open(cpf, encoding="utf-8").read().strip()
kind, pat = mode.split(":", 1)
os.makedirs(out, exist_ok=True)
name = os.path.basename(src)
tmp = out + "/_t"
tries = 0
seen = {}


def ok(s):
    global tries
    k = hashlib.sha1(s.encode()).digest()
    if k in seen:
        return seen[k]
    tries += 1
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp + "/a")
    os.makedirs(tmp + "/b")
    f = tmp + "/" + name
    with open(f, "w", encoding="utf-8") as fh:
        fh.write(s)
    cp_arg = write_cp_argfile(tmp + "/cp.arg", cp)

    def jc():
        return (
            subprocess.run(
                [J + "/bin/javac", "-J-XX:TieredStopAtLevel=1", "-nowarn", "-proc:none", "-implicit:none", "--release", rel, cp_arg, "-d", tmp + "/a", f],
                capture_output=True,
            ).returncode
            == 0
        )

    def gp():
        # External gp-f has no verified @argfile support; cp is a single argv element.
        gp_exe = os.environ.get("GP", G + "/gp-f")
        gp_cp = cp or str(empty_dir())
        check_gp_cp_limit(gp_cp, gp_exe)
        return subprocess.run(
            [gp_exe, J, gp_cp, rel, tmp + "/b", f],
            capture_output=True,
            text=True,
            env=dict(os.environ, JAVA_HOME=J),
        )

    if kind == "refuse":
        if os.environ.get("RD"):
            g = subprocess.run(
                [os.environ["RD"], "--verbose", "-nowarn", "-proc:none", "--release", rel, cp_arg, "-d", tmp + "/b", f],
                capture_output=True,
                text=True,
                env=dict(os.environ, JAVA_HOME=J, REDEYE_TRACE="1"),
            )
            r = bool(re.search("-> Normal: .*" + pat, g.stdout + g.stderr)) and jc()
        else:
            g = gp()
            r = bool(re.search("REFUSED .*" + pat, g.stdout + g.stderr)) and jc()
    else:
        r = False
        if jc():
            gp()
            for d, _, fs in os.walk(tmp + "/a"):
                for x in fs:
                    q = d.replace(tmp + "/a", tmp + "/b") + "/" + x
                    if re.search(pat, x) and os.path.exists(q) and open(q, "rb").read() != open(d + "/" + x, "rb").read():
                        r = True
    seen[k] = r
    return r


def nocom(s):
    out_parts = []
    i = 0
    for m in re.finditer(r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|//[^\n]*|/\*.*?\*/', s, re.S):
        out_parts.append(s[i : m.start()])
        i = m.end()
        if m[0][0] != "/":
            out_parts.append(m[0])
    return "".join(out_parts) + s[i:]


def units(s):
    """Candidate spans: statements/members ending in ; or a balanced block."""
    r = []
    st = []
    toks = [(m.start(), m[0]) for m in re.finditer(r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|[{}();,]', s)]
    start = [0]
    par = 0
    ps = []
    for p, t in toks:
        if t == "{":
            st.append((p, start[-1], par))
            start.append(p + 1)
            ps.append(par)
            par = 0
        elif t == "}":
            if not st:
                return r
            o, b, _pp = st.pop()
            start.pop()
            par = ps.pop()
            r.append((b, p + 1))
            r.append((o + 1, p))
            if par == 0:
                start[-1] = p + 1
        elif t == "(":
            par += 1
            start_par.append(p)
        elif t == ")":
            par -= 1
            q = start_par.pop()
            r.append((q + 1, p))
            m = re.search(r"\.\s*(<[^<>]*>)?\s*\w+\s*$", s[:q])
            if m:
                r.append((m.start(), p + 1))
        elif t == ",":
            pass
        elif t == ";" and par == 0:
            r.append((start[-1], p + 1))
            start[-1] = p + 1
    return r


start_par = []
s = nocom(open(src, encoding="utf-8").read())
s = re.sub(r"\n\s*\n+", "\n", s)
if not ok(s):
    s = open(src, encoding="utf-8").read()
    print("without comments: not reproduced; whole:", ok(s))
if not ok(s):
    sys.exit("not reproduced")
ch = True
while ch and time.time() < lim:
    ch = False
    start_par.clear()
    u = sorted(set(units(s)), key=lambda x: (x[0] - x[1]))
    i = 0
    while i < len(u) and time.time() < lim:
        a, b = u[i]
        i += 1
        if b > len(s) or not s[a:b].strip():
            continue
        t = s[:a] + s[b:]
        if ok(t):
            s = t
            ch = True
            n = b - a
            nu = []
            for x, y in u[i:]:
                if y <= a:
                    nu.append((x, y))
                elif x >= b:
                    nu.append((x - n, y - n))
                elif x <= a and y >= b:
                    nu.append((x, y - n))
            u = nu
            i = 0
            with open(out + "/" + name, "w", encoding="utf-8") as fh:
                fh.write(s)
s = re.sub(r"\n\s*\n+", "\n", s)
with open(out + "/" + name, "w", encoding="utf-8") as fh:
    fh.write(s)
print(tries, "tries", len(s), "bytes")
shutil.rmtree(tmp, ignore_errors=True)
