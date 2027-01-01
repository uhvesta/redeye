"""Small Maven model: effective poms, compile class paths, downloads from Maven Central with sha1 check."""
import hashlib
import os
import pathlib
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

_HERE = str(pathlib.Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from common import gcj_dir, maven_base, repo_dir, work_dir  # noqa: E402

G = str(gcj_dir())
REPO = str(repo_dir())
JARS = str(gcj_dir() / "jars")
BASE = maven_base()
NONE_DIR = str(work_dir() / "empty")


class Missing(Exception):
    pass


stats = {"files": 0, "bytes": 0}


def get(url):
    for k in range(4):
        try:
            with urllib.request.urlopen(
                urllib.request.Request(url, headers={"User-Agent": "pom-fetch/1.0"}), timeout=120
            ) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise Missing(url)
            if k == 3:
                raise
        except (urllib.error.URLError, OSError):
            if k == 3:
                raise


def fetch(g, a, v, ext, cl=""):
    n = f"{a}-{v}{'-' + cl if cl else ''}.{ext}"
    rel = f"{g.replace('.', '/')}/{a}/{v}/{n}"
    p = f"{JARS}/{rel}"
    if os.path.exists(p):
        return p
    if os.path.exists(p + ".missing") or v.endswith("SNAPSHOT"):
        raise Missing(rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    try:
        b = get(BASE + rel)
    except Missing:
        open(p + ".missing", "w").close()
        raise
    want = get(BASE + rel + ".sha1").decode().split()[0].lower()
    if hashlib.sha1(b).hexdigest() != want:
        raise Exception("sha1 " + rel)
    with open(p + ".tmp", "wb") as fh:
        fh.write(b)
    os.rename(p + ".tmp", p)
    stats["files"] += 1
    stats["bytes"] += len(b)
    return p


def strip(e):
    for x in e.iter():
        if isinstance(x.tag, str):
            x.tag = x.tag.split("}")[-1]
    return e


def T(e, k, d=None):
    x = e.find(k) if e is not None else None
    return x.text.strip() if x is not None and x.text else d


def jdkok(s, v=24):
    num = lambda x: int(x.split(".")[1] if x.startswith("1.") else x.split(".")[0])
    s = s.strip()
    if s[0] in "[(":
        lo, _, hi = s[1:-1].partition(",")
        if "," not in s:
            return num(lo) == v
        lo = lo.strip()
        hi = hi.strip()
        return (not lo or v > num(lo) or (v == num(lo) and s[0] == "[")) and (
            not hi or v < num(hi) or (v == num(hi) and s[-1] == "]")
        )
    return s == str(v) or s == f"1.{v}"


class Pom:
    def __init__(s, root, path=None):
        s.root = root
        s.path = path
        par = root.find("parent")
        s.a = T(root, "artifactId")
        s.g = T(root, "groupId") or T(par, "groupId")
        s.v = T(root, "version") or T(par, "version")
        s.pk = T(root, "packaging", "jar")
        s.pg = (T(par, "groupId"), T(par, "artifactId"), T(par, "version")) if par is not None else None
        s.rel = (
            (T(par, "relativePath") if par.find("relativePath") is not None else "../pom.xml")
            if par is not None
            else None
        )
        s.act = [root]
        for p in root.findall("profiles/profile"):
            j = T(p, "activation/jdk")
            dflt = T(p, "activation/activeByDefault") == "true"
            if dflt or (j and jdkok(j)):
                s.act.append(p)


local = {}
bypath = {}


def load_repo():
    for d, ds, fs in os.walk(REPO):
        ds[:] = [x for x in ds if x not in (".git", "target")]
        if "pom.xml" in fs:
            p = d + "/pom.xml"
            try:
                m = Pom(strip(ET.parse(p).getroot()), p)
            except ET.ParseError:
                continue
            bypath[os.path.realpath(p)] = m
            local.setdefault((m.g, m.a, m.v), []).append(m)


_pc = {}


def pom(g, a, v):
    k = (g, a, v)
    if k in local:
        return sorted(local[k], key=lambda m: ("showcase" in m.path or "samples" in m.path, m.path))[0]
    if k not in _pc:
        try:
            _pc[k] = Pom(strip(ET.parse(fetch(g, a, v, "pom")).getroot()))
        except Missing as e:
            _pc[k] = e
    if isinstance(_pc[k], Exception):
        raise _pc[k]
    return _pc[k]


def parent(m):
    if not m.pg:
        return None
    if m.path and m.rel:
        p = os.path.realpath(os.path.join(os.path.dirname(m.path), m.rel))
        if os.path.isdir(p):
            p += "/pom.xml"
        q = bypath.get(p)
        if q and (q.a == m.pg[1]):
            return q
    return pom(*m.pg)


class Eff:
    pass


_ec = {}


def interp(s, props):
    if s is None:
        return None
    for _ in range(10):
        n = re.sub(r"\$\{([^}]+)\}", lambda x: props.get(x[1], x[0]), s)
        if n == s:
            break
        s = n
    return s


def dep(e, pr):
    f = lambda k, d=None: interp(T(e, k, d), pr)
    return dict(
        g=f("groupId"),
        a=f("artifactId"),
        v=f("version"),
        scope=f("scope"),
        type=f("type", "jar"),
        cl=f("classifier", "") or "",
        opt=f("optional") == "true",
        ex=[
            (interp(T(x, "groupId"), pr), interp(T(x, "artifactId"), pr))
            for x in e.findall("exclusions/exclusion")
        ],
    )


key = lambda d: (
    d["g"],
    d["a"],
    d["type"] if d["type"] != "test-jar" else "jar",
    d["cl"] or ("tests" if d["type"] == "test-jar" else ""),
)


def eff(m):
    if id(m) in _ec:
        return _ec[id(m)]
    chain = [m]
    while (p := parent(chain[-1])):
        chain.append(p)
    pr = {}
    for x in reversed(chain):
        for s in x.act:
            for q in s.findall("properties/*"):
                pr[q.tag] = (q.text or "").strip()
    e = Eff()
    e.m = m
    e.chain = chain
    v = interp(m.v, pr)
    pr.update(
        {
            "project.version": v,
            "pom.version": v,
            "version": v,
            "project.groupId": m.g,
            "pom.groupId": m.g,
            "groupId": m.g,
            "project.artifactId": m.a,
            "artifactId": m.a,
        }
    )
    if m.path:
        pr["project.basedir"] = pr["basedir"] = os.path.dirname(m.path)
        pr["project.build.directory"] = NONE_DIR
    if m.pg:
        pr.update(
            {
                "project.parent.version": m.pg[2],
                "project.parent.groupId": m.pg[0],
                "parent.version": m.pg[2],
            }
        )
    e.props = pr
    e.g = m.g
    e.a = m.a
    e.v = v
    man = {}
    imps = []
    e.deps = {}
    for x in chain:
        for s in x.act:
            for d in s.findall("dependencyManagement/dependencies/dependency"):
                d = dep(d, pr)
                if d["scope"] == "import":
                    imps.append(d)
                else:
                    man.setdefault(key(d), d)
            for d in s.findall("dependencies/dependency"):
                d = dep(d, pr)
                e.deps.setdefault(key(d), d)
    for d in imps:
        for k, q in eff(pom(d["g"], d["a"], d["v"])).man.items():
            man.setdefault(k, q)
    e.man = man
    _ec[id(m)] = e
    return e


def ver(v):
    if v and v[0] in "[(":
        c = re.findall(r"[\w.\-]+", v)
        return c[0]
    return v


def classpath(e, scopes=("compile", "provided", "system")):
    """Nearest-wins resolution; returns (deps, missing)."""
    out = {}
    miss = []
    q = []
    for k, d in e.deps.items():
        d = dict(d)
        mg = e.man.get(k)
        if mg:
            d["v"] = d["v"] or mg["v"]
            d["scope"] = d["scope"] or mg["scope"]
            d["ex"] = d["ex"] + mg["ex"]
        d["scope"] = d["scope"] or "compile"
        q.append((d, frozenset(d["ex"]), 1))
    while q:
        nq = []
        for d, ex, lv in q:
            k = key(d)
            if k in out:
                continue
            out[k] = d
            if d["scope"] not in scopes:
                continue
            if not d["v"]:
                miss.append(("noversion",) + k)
                continue
            d["v"] = ver(d["v"])
            try:
                c = eff(pom(d["g"], d["a"], d["v"]))
            except Missing:
                miss.append(("pom", d["g"], d["a"], d["v"]))
                continue
            for kk, t in c.deps.items():
                t = dict(t)
                own = c.man.get(kk)
                mg = e.man.get(kk)
                if own:
                    t["v"] = t["v"] or own["v"]
                    t["scope"] = t["scope"] or own["scope"]
                    t["ex"] = t["ex"] + own["ex"]
                if mg:
                    t["v"] = mg["v"] or t["v"]
                    t["scope"] = mg["scope"] or t["scope"]
                    t["ex"] = t["ex"] + mg["ex"]
                t["scope"] = t["scope"] or "compile"
                if t["opt"] or t["scope"] != "compile":
                    continue
                if any((g in ("*", t["g"])) and (a in ("*", t["a"])) for g, a in ex):
                    continue
                if d["scope"] != "compile":
                    t["scope"] = d["scope"]
                nq.append((t, ex | frozenset(t["ex"]), lv + 1))
        q = nq
    return [d for d in out.values() if d["scope"] in scopes], miss


def _parse_release(raw):
    if not raw:
        return None
    s = raw.strip()
    if not re.fullmatch(r"\d+(?:\.\d+)*", s):
        return None
    parts = s.split(".")
    return int(parts[1]) if parts[0] == "1" and len(parts) > 1 else int(parts[0])


def release(e):
    r = (
        e.props.get("maven.compiler.release")
        or e.props.get("maven.compiler.target")
        or e.props.get("maven.compiler.source")
    )
    how = "property"
    for x in e.chain:
        for s in x.act:
            for pl in s.findall("build/plugins/plugin") + s.findall("build/pluginManagement/plugins/plugin"):
                if T(pl, "artifactId") == "maven-compiler-plugin":
                    c = (
                        T(pl, "configuration/release")
                        or T(pl, "configuration/target")
                        or T(pl, "configuration/source")
                    )
                    if c:
                        parsed = _parse_release(interp(c, e.props))
                        if parsed is not None:
                            return parsed, "plugin"
    if r:
        parsed = _parse_release(interp(r, e.props))
        if parsed is not None:
            return parsed, how
    return 8, "none"


def procpaths(e):
    out = []
    for x in e.chain:
        for s in x.act:
            for p in [q for b in s.findall("build") for q in b.findall(".//annotationProcessorPaths/path")]:
                g, a, v = [interp(T(p, k), e.props) for k in ("groupId", "artifactId", "version")]
                if not v:
                    mg = e.man.get((g, a, "jar", ""))
                    v = mg and mg["v"]
                if (g, a) not in [(o[0], o[1]) for o in out]:
                    out.append((g, a, v))
    return out
