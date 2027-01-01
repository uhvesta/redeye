"""sana.py SAMPLE [K]: self time, callers of memmove/alloc, inclusive time per function (excludes waits).

macOS only: parses text output from `sample(1)`.
Linux `perf` equivalent (e.g. from `prof.sh` writing `$NAME.perf.data`):
  - Flat self/inclusive summary:
      `perf report -i FILE.perf.data --stdio --no-children -g none --percent-limit 0.1`
      `perf report -i FILE.perf.data --stdio --children --call-graph graph,0.1,caller`
  - Sample-by-sample stack parser mirroring this script:
      `perf script -i FILE.perf.data -F comm,tid,ip,sym,dso`
      (blank-line separated stacks, leaf frame first) with the same Blood symbol
      cleanup (`$[0-9a-f]{20,}`, `blood$`, `langserve_langserve.` -> `ls.`),
      Linux wait frames (`futex`, `__futex_abstimed_wait_common`, `epoll_wait`,
      `epoll_pwait`, `poll`, `ppoll`, `wait4`, `__wait4`, `waitpid`,
      `nanosleep`, `clock_nanosleep`, `pthread_cond_wait`), and Linux
      glibc/TLS frames (`__memmove_*`, `__memcpy_*`, `__memset_*`, `malloc`,
      `calloc`, `realloc`, `free`, `_int_malloc`, `_int_free`, `__tls_get_addr`).
    Note: `perf record -g` needs frame pointers or `--call-graph dwarf`, and
    unstripped symbols to avoid `[unknown]` frames.
"""
import collections
import re
import sys

rows = []
for l in open(sys.argv[1], encoding="utf-8", errors="replace"):
    if "Sort by top" in l or "Total number in stack" in l:
        break
    m = re.match(r"^([\s+!:|]*)(\d+) (.+?)  \(in ", l)
    if m:
        rows.append(
            (
                len(m[1]),
                int(m[2]),
                re.sub(r"\$[0-9a-f]{20,}.*", "", m[3]).replace("blood$", "").replace("langserve_langserve.", "ls."),
            )
        )
    elif re.match(r"^([\s+!:|]*)(\d+) (Thread|\?\?\?)", l):
        m = re.match(r"^([\s+!:|]*)(\d+) (.*)", l)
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
WAIT = {
    "__ulock_wait2",
    "__psynch_cvwait",
    "kevent",
    "__semwait_signal",
    "semaphore_wait_trap",
    "__wait4",
    "__ulock_wait",
    "mach_msg2_trap",
}
stack = []
for i, (d, n, f) in enumerate(rows):
    while stack and rows[stack[-1]][0] >= d:
        stack.pop()
    stack.append(i)
    s = n - kids[i]
    if s <= 0 or f in WAIT:
        continue
    tot += s
    slf[f] += s
    fr = [rows[j][2] for j in stack]
    for x in set(fr):
        inc[x] += s
    if "memmove" in f or f == "_platform_memset" or "malloc" in f or "free" in f or f == "_tlv_get_addr":
        c = [
            x
            for x in fr
            if not re.search(
                r"mem(move|set)|malloc|free|tlv|buf_|rt\.|szone|tiny|small|^std\.|__blood|realloc|DYLD|stub", x
            )
        ]
        mm[(f if "mem" in f else "alloc/tlv") + " < " + " < ".join(reversed(c[-3:]))] += s
print("busy samples", tot)
if tot == 0:
    sys.exit(0)
k = int(sys.argv[2]) if len(sys.argv) > 2 else 25
print("SELF")
for f, n in slf.most_common(k):
    print(f"  {100 * n / tot:5.1f}% {f}")
print("CALLERS")
for f, n in mm.most_common(k):
    print(f"  {100 * n / tot:5.1f}% {f[:230]}")
print("INCL")
for f, n in inc.most_common(k * 3):
    print(f"  {100 * n / tot:5.1f}% {f}")
