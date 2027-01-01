"""sana.py SAMPLE [K]: self time, callers of memmove/alloc, inclusive time per function (excludes waits).

Auto-detects macOS `sample(1)` text output and Linux `perf script` call stacks.
Linux `perf` workflow (e.g. from `prof.sh` writing `$NAME.perf.data`):
  - Sample-by-sample stack input parsed by this script:
      `perf script -i FILE.perf.data -F comm,tid,ip,sym,dso`
      (also accepts default `perf script -i FILE.perf.data` with timestamps/events,
      blank-line separated stacks, leaf frame first) with the same Blood symbol
      cleanup (`$[0-9a-f]{20,}`, `blood$`, `langserve_langserve.` -> `ls.`),
      Linux wait frames (`futex`, `__futex_abstimed_wait_common`, `epoll_wait`,
      `epoll_pwait`, `poll`, `ppoll`, `wait4`, `__wait4`, `waitpid`,
      `nanosleep`, `clock_nanosleep`, `pthread_cond_wait`), and Linux
      glibc/TLS frames (`__memmove_*`, `__memcpy_*`, `__memset_*`, `malloc`,
      `calloc`, `realloc`, `free`, `_int_malloc`, `_int_free`, `__tls_get_addr`).
    Note: `perf record -g` needs frame pointers or `--call-graph dwarf`, and
    unstripped symbols to avoid `[unknown]` frames.
  - Built-in flat/children summary alternatives:
      `perf report -i FILE.perf.data --stdio --no-children -g none --percent-limit 0.1`
      `perf report -i FILE.perf.data --stdio --children --call-graph graph,0.1,caller`
"""
import collections
import re
import sys

SAMPLE_WAIT = {
    "__ulock_wait2",
    "__psynch_cvwait",
    "kevent",
    "__semwait_signal",
    "semaphore_wait_trap",
    "__wait4",
    "__ulock_wait",
    "mach_msg2_trap",
}

PERF_WAIT = {
    "futex",
    "__futex_abstimed_wait_common",
    "epoll_wait",
    "epoll_pwait",
    "poll",
    "ppoll",
    "wait4",
    "__wait4",
    "waitpid",
    "nanosleep",
    "clock_nanosleep",
    "pthread_cond_wait",
}

_SAMPLE_FRAME_RE = re.compile(r"^([\s+!:|]*)(\d+) (.+?)  \(in ")
_SAMPLE_ANON_RE = re.compile(r"^([\s+!:|]*)(\d+) (Thread|\?\?\?)")
_SAMPLE_ANON_CAP_RE = re.compile(r"^([\s+!:|]*)(\d+) (.*)")
_SAMPLE_SKIP_CALLER_RE = re.compile(
    r"mem(move|set)|malloc|free|tlv|buf_|rt\.|szone|tiny|small|^std\.|__blood|realloc|DYLD|stub"
)

_PERF_HDR_EVENT_RE = re.compile(
    r"^\S.*?\s+\d+(?:/\d+)?\s+(?:\[\d+\]\s+)?\d+\.\d+:\s+(?:\d+\s+)?\S+:\s*(.*)$"
)
_PERF_HDR_SIMPLE_RE = re.compile(r"^\S.*?\s+\d+(?:/\d+)?\s*$")
_PERF_HDR_NO_CG_RE = re.compile(
    r"^\S.*?\s+\d+(?:/\d+)?\s+((?:0x)?[0-9a-fA-F]{4,}\s+.*?\((?:[^()]|\([^()]*\))*\))\s*$"
)
_PERF_FRAME_RE = re.compile(r"^\s+(?:0x)?[0-9a-fA-F]+\s+(.+?)\s*$")
_PERF_INLINE_FRAME_RE = re.compile(r"^(?:0x)?[0-9a-fA-F]+\s+(.+?)\s*$")
_PERF_DSO_TAIL_RE = re.compile(r"\s+\((?:[^()]|\([^()]*\))*\)\s*$")
_PERF_OFFSET_RE = re.compile(r"\+0x[0-9a-fA-F]+(?:/0x[0-9a-fA-F]+)?$")
_PERF_SYMVER_RE = re.compile(r"(?:@@[\w.]+|@GLIBC[\w.]*)$")
_PERF_SKIP_CALLER_RE = re.compile(
    r"mem(move|cpy|set)|malloc|calloc|realloc|free|tlv|tls_get_addr|buf_|rt\.|szone|tiny|small|^std\.|__blood|DYLD|stub"
)


def _clean_sym(name):
    return (
        re.sub(r"\$[0-9a-f]{20,}.*", "", name)
        .replace("blood$", "")
        .replace("langserve_langserve.", "ls.")
    )


def _is_perf_mem(f):
    return "memmove" in f or "memcpy" in f or "memset" in f


def _is_perf_alloc(f):
    return (
        "malloc" in f
        or "calloc" in f
        or "realloc" in f
        or "free" in f
        or f == "__tls_get_addr"
        or f == "_tlv_get_addr"
    )


def _parse_perf_frame(line, indented=True):
    m = (_PERF_FRAME_RE if indented else _PERF_INLINE_FRAME_RE).match(line)
    if not m:
        return None
    raw = m[1]
    body = _PERF_DSO_TAIL_RE.sub("", raw)
    if body == raw and body.startswith("(") and body.endswith(")"):
        if body.count("(") == 1 or body.endswith(" (deleted))"):
            return "[unknown]"
    body = _PERF_OFFSET_RE.sub("", body)
    body = _PERF_SYMVER_RE.sub("", body)
    return _clean_sym(body) if body else "[unknown]"


def detect_format(lines):
    seen_perf_hdr = False
    checked = 0
    for l in lines:
        s = l.strip()
        if not s or s.startswith("#"):
            continue
        checked += 1
        if (
            l.startswith(("Analysis of sampling ", "Call graph:", "Sampling process "))
            or "Sort by top" in l
            or "Total number in stack" in l
            or _SAMPLE_FRAME_RE.match(l)
            or _SAMPLE_ANON_RE.match(l)
        ):
            return "sample"
        if _PERF_HDR_EVENT_RE.match(l) or _PERF_HDR_NO_CG_RE.match(l):
            return "perf_script"
        if _PERF_HDR_SIMPLE_RE.match(l):
            seen_perf_hdr = True
            if checked >= 200:
                break
            continue
        if _PERF_FRAME_RE.match(l) and (seen_perf_hdr or _PERF_DSO_TAIL_RE.search(l)):
            return "perf_script"
        seen_perf_hdr = False
        if checked >= 200:
            break
    return "sample"


def parse_sample(lines):
    rows = []
    for l in lines:
        if "Sort by top" in l or "Total number in stack" in l:
            break
        m = _SAMPLE_FRAME_RE.match(l)
        if m:
            rows.append((len(m[1]), int(m[2]), _clean_sym(m[3])))
        elif _SAMPLE_ANON_RE.match(l):
            m = _SAMPLE_ANON_CAP_RE.match(l)
            rows.append((len(m[1]), int(m[2]), m[3][:20]))
    inc = collections.Counter()
    slf = collections.Counter()
    mm = collections.Counter()
    tot = 0
    kids = [0] * len(rows)
    stack = []
    for i, (d, n, _f) in enumerate(rows):
        while stack and rows[stack[-1]][0] >= d:
            stack.pop()
        if stack:
            kids[stack[-1]] += n
        stack.append(i)
    stack = []
    for i, (d, n, f) in enumerate(rows):
        while stack and rows[stack[-1]][0] >= d:
            stack.pop()
        stack.append(i)
        s = n - kids[i]
        if s <= 0 or f in SAMPLE_WAIT:
            continue
        tot += s
        slf[f] += s
        fr = [rows[j][2] for j in stack]
        for x in set(fr):
            inc[x] += s
        if "memmove" in f or f == "_platform_memset" or "malloc" in f or "free" in f or f == "_tlv_get_addr":
            c = [x for x in fr if not _SAMPLE_SKIP_CALLER_RE.search(x)]
            mm[(f if "mem" in f else "alloc/tlv") + " < " + " < ".join(reversed(c[-3:]))] += s
    return tot, slf, mm, inc


def parse_perf_script(lines):
    inc = collections.Counter()
    slf = collections.Counter()
    mm = collections.Counter()
    tot = 0
    frames = []
    pending = None

    def flush():
        nonlocal tot, frames, pending
        if not frames and pending is not None:
            frames = [pending]
        cur = frames
        frames = []
        pending = None
        if not cur or any(x in PERF_WAIT for x in cur):
            return
        tot += 1
        f = cur[0]
        slf[f] += 1
        for x in set(cur):
            inc[x] += 1
        if _is_perf_mem(f) or _is_perf_alloc(f):
            fr = list(reversed(cur))
            c = [x for x in fr if not _PERF_SKIP_CALLER_RE.search(x)]
            mm[(f if _is_perf_mem(f) else "alloc/tlv") + " < " + " < ".join(reversed(c[-3:]))] += 1

    for l in lines:
        if not l.strip():
            flush()
            continue
        if l.lstrip().startswith("#"):
            flush()
            continue
        if l[0].isspace():
            sym = _parse_perf_frame(l, indented=True)
            if sym is not None:
                frames.append(sym)
            continue
        flush()
        m = _PERF_HDR_EVENT_RE.match(l)
        if m:
            tail = m[1].strip()
            if tail:
                pending = _parse_perf_frame(tail, indented=False)
            continue
        m = _PERF_HDR_NO_CG_RE.match(l)
        if m:
            pending = _parse_perf_frame(m[1], indented=False)
            continue
        if _PERF_HDR_SIMPLE_RE.match(l):
            continue
    flush()
    return tot, slf, mm, inc


def parse_lines(lines):
    fmt = detect_format(lines)
    if fmt == "perf_script":
        return parse_perf_script(lines)
    return parse_sample(lines)


def emit_report(tot, slf, mm, inc, k=25):
    print("busy samples", tot)
    if tot == 0:
        return
    print("SELF")
    for f, n in slf.most_common(k):
        print(f"  {100 * n / tot:5.1f}% {f}")
    print("CALLERS")
    for f, n in mm.most_common(k):
        print(f"  {100 * n / tot:5.1f}% {f[:230]}")
    print("INCL")
    for f, n in inc.most_common(k * 3):
        print(f"  {100 * n / tot:5.1f}% {f}")


def main(argv=None):
    argv = sys.argv if argv is None else argv
    with open(argv[1], encoding="utf-8", errors="replace") as fh:
        lines = list(fh)
    tot, slf, mm, inc = parse_lines(lines)
    if tot == 0:
        print("busy samples 0")
        sys.exit(0)
    k = int(argv[2]) if len(argv) > 2 else 25
    emit_report(tot, slf, mm, inc, k)


if __name__ == "__main__":
    main()
