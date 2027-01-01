#!/usr/bin/env -S python3 -I
"""incfuzz.py EXE TARGET EDITS [SEED]: fuzz the persistent worker with random source edits.

Applies one or more edits per round to a copy of TARGET's sources, then compares
the warm worker's jar and verdict against a cold compile of the same sources.
Prints the first difference, verdict mismatch, or lost error encountered.

Environment variables:
  REDEYE_WORK     Work directory (default: ~/redeye-work)
  JAVA_HOME       JDK to use (default: auto-detect JDK 24, then any JDK)
  REDEYE_CP       Classpath file override (default: $REDEYE_WORK/corpus/cp)
  REDEYE_AQ_JSON  Optional Bazel aquery JSON file (default: $REDEYE_WORK/bz/aq.json)
  FUZZ_JAVAC      Value for REDEYE_JAVAC env var (default: off)
"""
from __future__ import annotations

import collections
import os
import random
import re
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import incbench as b  # noqa: E402


ID = re.compile(r"[A-Za-z_$][\w$]*")
METH = re.compile(
    r"\n( +)((?:public |private |protected |static |final |abstract |synchronized |default )*)"
    r"((?:<[^>\n]*> )?)([\w.]+(?:<[^\n(){}]*>)?(?:\[\])*) (\w+)\(([^()\n]*)\)([^;{}()\n]*)([{;])"
)
FIELD = re.compile(
    r"\n( +)((?:public |private |protected |static |final )+)([\w.<>\[\], ?]+?) (\w+)( = [^;\n{}]*)?;"
)
CLS = re.compile(
    r"\n *((?:public |private |protected |static |final |abstract |sealed )*)(class|interface|enum|record) (\w+)([^{\n]*)\{"
)


def verdict(r) -> int | str:
    if hasattr(r, "exit_code"):
        m = re.search(r"reason=(.*)", r.output)
        return 0 if r.exit_code == 0 else m[1] if m else r.output[:200]
    m = re.search(r"-> Normal: (.*)", r.stderr)
    return 0 if r.returncode == 0 else m[1] if m else r.stderr[-200:]


def format_worker_failure(
    prefix: str,
    resp=None,
    stderr_tail: str = "",
    stderr_path: str = "",
) -> str:
    """Build a concise diagnostic message including worker output and stderr tail."""
    lines = [prefix]
    out = getattr(resp, "output", "") if resp is not None else ""
    if out:
        out_tail = "\n".join(out.strip().splitlines()[-40:])
        if out_tail:
            lines.append("--- worker output ---")
            lines.append(out_tail)
    tail = stderr_tail.strip()
    if tail:
        label = (
            f"--- worker stderr tail ({stderr_path}) ---"
            if stderr_path
            else "--- worker stderr tail ---"
        )
        lines.append(label)
        lines.append(tail)
    return "\n".join(lines)


def main() -> None:
    if len(sys.argv) < 4:
        sys.exit(f"usage: {sys.argv[0]} EXE TARGET EDITS [SEED]")
    exe = os.path.realpath(sys.argv[1])
    name = sys.argv[2]
    num_edits = int(sys.argv[3])
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    rng = random.Random(seed)
    b.ENV["REDEYE_JAVAC"] = os.environ.get("FUZZ_JAVAC", "off")
    print(
        b.format_jdk_banner(
            b.J24_PATH,
            b.J24_SOURCE,
            tool="incfuzz.py",
            work=b.WORK,
            cp_file=b.CP_FILE,
            fuzz_javac=b.ENV["REDEYE_JAVAC"],
            env_cp_explicit=bool(os.environ.get("REDEYE_CP")),
        ),
        file=sys.stderr,
        flush=True,
    )

    os.makedirs(b.W, exist_ok=True)
    worker = None
    stat: collections.Counter[str] = collections.Counter()
    kinds: collections.Counter[str] = collections.Counter()
    share: list[tuple[bool, int]] = []
    try:
        try:
            t = b.bazel_target(name, b.W)
        except FileNotFoundError as exc:
            sys.exit(f"incfuzz.py: {exc}")
        worker = b.Worker(exe)
        orig = {p: open(p, encoding="utf-8", newline="").read() for p in t.src}
        cur = dict(orig)
        names = collections.Counter(x for s in orig.values() for x in set(ID.findall(s)))
        shared = [x for x, c in names.items() if 2 <= c] or ["zz"]
        types = [m[3] for s in orig.values() for m in CLS.finditer(s)] or ["Object"]

        def pick(rx, s):
            ms = list(rx.finditer(s))
            return rng.choice(ms) if ms else None

        def sub(s, m, x):
            return s[: m.start()] + x + s[m.end() :]

        seq = [0]

        def edit(s: str):
            seq[0] += 1
            n = seq[0]
            kind = rng.choice(
                [
                    "body", "body", "body", "literal", "drop", "line", "lines",
                    "addm", "addm", "addpriv", "overload", "overload", "rename",
                    "ret", "param", "vis", "static", "fin", "const", "addf",
                    "nested", "ext", "import", "importstar", "type", "throws",
                    "default", "enumc", "swap", "anno",
                ]
                + ["va", "va", "va", "ctorva", "ctorva", "wide", "wide", "const", "unfinal", "fieldwide"] * 2
            )
            m = pick(METH, s)
            if kind == "body" and m and m[8] == "{":
                return kind, s[: m.end()] + f" int zz{n} = {n}; if (zz{n} > 3) zz{n}++; " + s[m.end() :]
            if kind == "literal":
                x = pick(re.compile(r"(?<=[ (,])\d{1,3}(?=[;,)])"), s)
                return (kind, sub(s, x, str(rng.randrange(200)))) if x else None
            if kind == "drop":
                x = pick(re.compile(r"\n +(?!return|throw|\})[\w.]+\([^{}\n]*\);(?=\n)"), s)
                return (kind, sub(s, x, "")) if x else None
            if kind == "line":
                return kind, s.replace("\n", "\n\n", 1)
            if kind == "lines" and m:
                return kind, s[: m.start()] + "\n// x" + s[m.start() :]
            if kind in ("addm", "addpriv") and m:
                nm = rng.choice(shared) if rng.random() < 0.7 else f"zz{n}"
                ty = rng.choice(["int", "String", "Object", rng.choice(types)])
                v = "0" if ty == "int" else "null"
                mods = (
                    "private static "
                    if kind == "addpriv"
                    else rng.choice(["public static ", "static ", "public default " if "interface " in s else "public ", "final "])
                )
                params = rng.choice(["", "int a", "Object a", "String a, int b"])
                return kind, s[: m.start()] + f"\n    {mods}{ty} {nm}({params}) {{ return {v}; }}" + s[m.start() :]
            if kind == "overload" and m and m[6]:
                ps = re.sub(
                    r"\b(int|long|String|Object|List|[A-Z]\w+)\b(?=[ <])",
                    lambda x: rng.choice(["int", "long", "Object", "String", x[0]]),
                    m[6],
                )
                g = m[3]
                return (
                    kind,
                    s[: m.start()]
                    + f'\n{m[1]}{m[2].replace("abstract ", "")}{g}{m[4]} {m[5]}({ps}) {{ throw new RuntimeException(); }}'
                    + s[m.start() :],
                )
            if kind == "rename" and m:
                return kind, s[: m.start(5)] + rng.choice([m[5] + "Q", rng.choice(shared)]) + s[m.end(5) :]
            if kind == "ret" and m and m[4] not in ("return", "new", "else"):
                return kind, s[: m.start(4)] + rng.choice(["int", "long", "Object", "String", "void", rng.choice(types)]) + s[m.end(4) :]
            if kind == "param" and m:
                return (
                    kind,
                    s[: m.start(6)]
                    + rng.choice(["", m[6] + (", " if m[6] else "") + f"int zz{n}", "Object o", "long a", m[6].replace("final ", "")])
                    + s[m.end(6) :],
                )
            if kind == "vis" and m:
                return (
                    kind,
                    s[: m.start(2)]
                    + rng.choice(["", "public ", "private ", "protected "])
                    + re.sub("public |private |protected ", "", m[2])
                    + s[m.end(2) :],
                )
            if kind == "static" and m:
                return kind, s[: m.start(2)] + (m[2].replace("static ", "") if "static " in m[2] else m[2] + "static ") + s[m.end(2) :]
            # Edits that callers compile with, to other code.
            if kind == "va" and m and "..." not in m[6] and "@Override" not in s[max(0, m.start() - 40) : m.end(1)]:
                return kind, s[: m.start(6)] + m[6] + (", " if m[6].strip() else "") + f"int... zz{n}" + s[m.end(6) :]
            if kind == "ctorva":
                x = pick(re.compile(r"\n +(?:public |private |protected )?([A-Z]\w+)\(([^()]*)\)(?: throws [\w, ]+)? \{\n"), s)
                return (kind, s[: x.start(2)] + x[2] + (", " if x[2].strip() else "") + f"int... zz{n}" + s[x.end(2) :]) if x and "..." not in x[2] else None
            if kind == "wide" and m:
                q = re.sub(r"\bint (?=\w)", "long ", m[6])
                q = q if q != m[6] else re.sub(r"\b(String|Path|List<[^<>]*>|Collection<[^<>]*>) (?=\w)", "Object ", m[6])
                return kind, s[: m.start(6)] + q + s[m.end(6) :]
            if kind in ("unfinal", "fieldwide"):
                x = pick(re.compile(r"static final (int|long|String|boolean) \w+ = "), s)
                if not x:
                    return None
                rep = x[0].replace("final ", "") if kind == "unfinal" else x[0].replace("int", "long").replace("String", "Object")
                return kind, sub(s, x, rep)
            f = pick(FIELD, s)
            if kind == "fin" and f:
                return kind, s[: f.start(2)] + (f[2].replace("final ", "") if "final " in f[2] else f[2] + "final ") + s[f.end(2) :]
            if kind == "const":
                x = pick(re.compile(r"(static final (?:int|long|boolean|String) \w+ = )([^;\n]+);"), s)
                if not x:
                    return None
                suffix = ' + 1' if ('int' in x[1] or 'long' in x[1]) else ' + "x"' if 'String' in x[1] else ' | true'
                alt = '"k"' if 'String' in x[1] else 'true' if 'boolean' in x[1] else '77'
                return kind, sub(s, x, x[1] + rng.choice([x[2] + suffix, alt]) + ";")
            if kind == "addf" and f:
                decl = rng.choice(["public static final int", "static final String", "private int", "Object"])
                fn = rng.choice(shared + [f"zz{n}"])
                init = rng.choice([" = null", "", " = 5"])
                return kind, s[: f.start()] + f"\n    {decl} {fn}{init};" + s[f.start() :]
            c = pick(CLS, s)
            if kind == "nested" and c:
                ck = rng.choice(["static class", "private static class", "interface", "enum"])
                cn = rng.choice(types + shared + [f"Zz{n}"])
                return kind, s[: c.end()] + f"\n  {ck} {cn} {{ }}\n" + s[c.end() :]
            if kind == "ext" and c and c[2] != "enum":
                ext_rep = rng.choice(
                    [
                        "",
                        c[4].split(" implements ")[0] + " ",
                        f" extends {rng.choice(types)} ",
                        (c[4].rstrip() + " implements java.io.Serializable ")
                        if "implements" not in c[4] and c[2] != "interface"
                        else c[4],
                    ]
                )
                return kind, s[: c.start(4)] + ext_rep + s[c.end(4) :]
            if kind == "type" and c:
                return kind, s[: c.start(1)] + rng.choice(["final ", "abstract ", "", "public ", "static "]) + c[1] + s[c.end(1) :]
            imp = pick(re.compile(r"\nimport ([\w.]+);"), s)
            if kind == "import" and imp:
                return kind, sub(s, imp, rng.choice(["", imp[0] + "\nimport java.util.List;", "\nimport java.awt.*;" + imp[0]]))
            if kind == "importstar" and imp:
                return kind, sub(s, imp, "\nimport " + imp[1].rsplit(".", 1)[0] + ".*;")
            if kind == "throws" and m:
                return kind, s[: m.start(7)] + rng.choice([" ", " throws Exception ", " throws java.io.IOException "]) + s[m.end(7) :]
            if kind == "default":
                x = pick(re.compile(r"\n( +)([\w<>\[\], ]+ \w+\([^()\n]*\));"), s)
                return (
                    (kind, sub(s, x, f"\n{x[1]}default {x[2]} {{ throw new RuntimeException(); }}"))
                    if x and "interface " in s and "return" not in x[0]
                    else None
                )
            if kind == "enumc":
                x = re.search(r"enum \w+[^{\n]*\{", s)
                return (kind, s[: x.end()] + f"\n  ZZ{n}," + s[x.end() :]) if x else None
            if kind == "swap" and m:
                ms = [x for x in METH.finditer(s) if x[8] == ";"]
                if len(ms) > 1:
                    a, z = ms[0], ms[-1]
                    return kind, s[: a.start()] + z[0] + s[a.end() : z.start()] + a[0] + s[z.end() :]
            if kind == "anno" and m:
                return kind, s[: m.end(1)] + rng.choice(["@Deprecated ", "@SafeVarargs ", '@SuppressWarnings("x") ']) + s[m.end(1) :]
            return None

        w_jar = os.path.join(b.W, "w.jar")
        c_jar = os.path.join(b.W, "c.jar")
        was = None
        wtxt: dict[str, str] = {}
        warmup_resp = worker.run(t, w_jar)[2]
        if warmup_resp.exit_code != 0:
            print(
                format_worker_failure(
                    f"incfuzz.py: initial warm-up compile failed for {name} "
                    f"(exit_code={warmup_resp.exit_code})",
                    resp=warmup_resp,
                    stderr_tail=worker.stderr_tail(),
                    stderr_path=worker.stderr_path,
                ),
                file=sys.stderr,
            )
            sys.exit(1)
        t0 = time.time()
        for i in range(num_edits):
            k0 = []
            for _ in range(rng.choice([1, 1, 1, 2, 3])):
                p = rng.choice(t.src)
                e = edit(cur[p])
                if e and e[1] != cur[p]:
                    k0.append((e[0], os.path.basename(p)))
                    cur[p] = e[1]
                    t.write(p, e[1])
            if not k0:
                continue
            for jar in (w_jar, c_jar):
                if os.path.exists(jar):
                    os.remove(jar)
            r = worker.run(t, w_jar, digests=rng.random() < 0.9)[2]
            c = b.cold(exe, t, c_jar)[2]
            ok = verdict(c) == 0
            stat["ok" if ok else "error"] += 1
            kinds.update(x for x, _ in k0)
            m = re.search(r"compiled=(\d+)", r.output)
            share.append((ok, int(m[1]) if m else -1))
            vr, vc = [re.sub(r"/\S*/(?=\w+\.java)", "", str(v)) for v in (verdict(r), verdict(c))]
            # The worker does not look further than text that does not parse.
            if vr.endswith(": syntax") and vc != "0":
                stat["syntax"] += 1
            elif vr != vc:
                print("VERDICT", i, k0, "warm:", vr[:200], "| cold:", vc[:200], m and m[0])
                stat["verdict"] += 1
            elif ok:
                x, y = b.classes(w_jar), b.classes(c_jar)
                d = [n for n in set(x) | set(y) if x.get(n) != y.get(n)]
                now = dict(y)
                if was is not None:
                    ed = {os.path.basename(q)[:-5] for q in t.src if cur[q] != wtxt[q]}
                    if any(
                        now.get(n) != was.get(n)
                        for n in set(now) | set(was)
                        if os.path.basename(n)[:-6].split("$")[0] not in ed
                    ):
                        stat["reached others"] += 1
                was, wtxt = now, dict(cur)
                if d:
                    print("DIFF", i, k0, d[:5], r.output[:200])
                    stat["diff"] += 1
            else:
                ef = re.search(r"(\w+)\.java:\d", vc)
                stat["error elsewhere"] += bool(ef and ef[1] + ".java" not in [x for _, x in k0])
                # Errors stay with some of the edits, the rest is taken back, so that most builds pass.
                if worker.run(t, w_jar)[2].exit_code == 0:
                    print("LOST ERROR", i, k0)
                    stat["lost"] += 1
                if rng.random() < 0.9:
                    for p in t.src:
                        if cur[p] != orig[p]:
                            cur[p] = orig[p]
                            t.write(p, orig[p])
            if len([p for p in t.src if cur[p] != orig[p]]) > 12:
                p = rng.choice([p for p in t.src if cur[p] != orig[p]])
                cur[p] = orig[p]
                t.write(p, orig[p])
        print(
            name, "seed", seed, dict(stat),
            f"{time.time() - t0:.0f} s, worker {worker.rss()} MB; kinds", dict(kinds),
        )
        vals = sorted(n for ok, n in share if ok and n >= 0)
        if vals:
            print(
                "files compiled in builds that passed: median",
                vals[len(vals) // 2], "mean", sum(vals) / len(vals), "of", len(t.src),
            )
    except Exception as exc:
        if worker is not None:
            tail = worker.stderr_tail()
            if tail and "worker stderr tail" not in str(exc):
                print(
                    format_worker_failure(
                        f"incfuzz.py: worker error ({type(exc).__name__}): {exc}",
                        stderr_tail=tail,
                        stderr_path=worker.stderr_path,
                    ),
                    file=sys.stderr,
                )
        raise
    finally:
        if worker is not None:
            worker.close()
        shutil.rmtree(b.W, ignore_errors=True)
    sys.exit(1 if any(stat[x] for x in ("diff", "verdict", "lost")) else 0)


if __name__ == "__main__":
    main()
