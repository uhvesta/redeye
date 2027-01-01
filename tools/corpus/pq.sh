#!/usr/bin/env bash
# pq.sh EXE...: instructions (1e9 when perf is available), CPU seconds, peak RSS,
# and class-file byte equality against javac references on corpus targets
# (and Dialogflow when $GCJ_DIR / $REDEYE_WORK/gcj is present).
#
# Environment variables:
#   REDEYE_WORK  Work directory (default: $HOME/redeye-work)
#   GCJ_DIR      Google Cloud Java harness directory (default: $REDEYE_WORK/gcj)
#   JAVA_HOME    JDK to use (default: auto-detect JDK 24, then any JDK on disk/PATH)
#   PQ_REPOS     Space-separated corpus repo names (set to "" for Dialogflow only)
#                (default: "jackson-databind commons-collections jsoup gson netty commons-io")
#   PQ_TIMER     Measurement backend: auto | perf | gtime | bsdtime | py (default: auto)

set -euo pipefail

if [ "$#" -lt 1 ]; then
    echo "usage: $0 EXE..." >&2
    exit 2
fi

WORK="${REDEYE_WORK:-$HOME/redeye-work}"

detect_java_home() {
    # Explicit JAVA_HOME wins (e.g. JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
    # when comparing --release 17 against JDK 17's own javac instead of JDK 24).
    # Otherwise prefer JDK 24, then the newest installed JDK, then javac on PATH.
    if [ -n "${JAVA_HOME:-}" ] && [ -x "$JAVA_HOME/bin/javac" ]; then
        printf '%s\n' "$JAVA_HOME"
        return 0
    fi
    local picked
    picked="$(python3 -I - <<'PY'
import glob, os, pathlib, re, shutil
pats = [
    "~/.local-jdks/*/Contents/Home",
    "~/.local-jdks/*/*/Contents/Home",
    "~/.local-jdks/*/*",
    "~/.local-jdks/*",
    "/Library/Java/JavaVirtualMachines/*/Contents/Home",
    "/usr/lib/jvm/*",
]
found = []
for pat in pats:
    for h in sorted(glob.glob(os.path.expanduser(pat))):
        p = pathlib.Path(h)
        rel = p / "release"
        if not rel.is_file() or not (p / "bin" / "javac").exists():
            continue
        m = re.search(r'^JAVA_VERSION="([^"]+)"', rel.read_text(errors="replace"), re.M)
        if not m:
            continue
        parts = re.findall(r"\d+", m.group(1))
        if not parts:
            continue
        ver = int(parts[1]) if parts[0] == "1" and len(parts) > 1 else int(parts[0])
        if ver == 24:
            print(p)
            raise SystemExit(0)
        found.append((ver, p))
if found:
    found.sort(key=lambda x: x[0], reverse=True)
    print(found[0][1])
    raise SystemExit(0)
javac = shutil.which("javac")
if javac:
    print(pathlib.Path(javac).resolve().parent.parent)
PY
)"
    if [ -n "$picked" ]; then
        printf '%s\n' "$picked"
        return 0
    fi
    echo "pq.sh: could not locate JDK (set JAVA_HOME)" >&2
    return 1
}

JAVA_HOME="$(detect_java_home)"
export JAVA_HOME

TIMER="${PQ_TIMER:-auto}"
if [ "$TIMER" = "auto" ]; then
    if command -v perf >/dev/null 2>&1 && perf stat -e instructions -- true >/dev/null 2>&1; then
        TIMER="perf"
    elif [ -x /usr/bin/time ] && /usr/bin/time --version 2>&1 | grep -qi gnu; then
        TIMER="gtime"
    elif [ "$(uname -s)" = "Darwin" ] && [ -x /usr/bin/time ]; then
        TIMER="bsdtime"
    else
        TIMER="py"
    fi
fi

case "$TIMER" in
    perf|gtime|bsdtime|py) ;;
    *)
        echo "pq.sh: unknown PQ_TIMER='$TIMER' (expected: auto | perf | gtime | bsdtime | py)" >&2
        exit 2
        ;;
esac

mkdir -p "$WORK"
WORK_CLEAN="${WORK%/}"
OUT="$(mktemp -d "${WORK_CLEAN}/pq.XXXXXX")"
validate_out() {
    local d="${1:-}"
    [ -n "$d" ] && [ "$d" != "/" ] && [ -d "$d" ] && [ ! -L "$d" ] || return 1
    case "$d" in
        "${WORK_CLEAN}"/pq.*) return 0 ;;
        *) return 1 ;;
    esac
}
cleanup() {
    if validate_out "${OUT:-}"; then
        rm -rf -- "$OUT"
    fi
}
trap cleanup EXIT

one() {
    local exe="$1"
    local name="$2"
    local cp_file="$3"
    local files_arg="$4"
    local ref="$5"
    local rel="${6:-17}"

    if ! validate_out "${OUT:-}"; then
        echo "pq.sh: refusing to clean unsafe temp dir: ${OUT:-}" >&2
        return 1
    fi
    rm -rf -- "$OUT/o" "$OUT/log" "$OUT/stat" "$OUT/cp.arg"
    mkdir -p "$OUT/o"

    local exe_abs
    exe_abs="$(python3 -I -c 'import os,sys; print(os.path.abspath(sys.argv[1]))' "$exe")"

    python3 -I - "$exe_abs" "$name" "$cp_file" "$files_arg" "$ref" "$rel" "$OUT" "$TIMER" <<'PY'
import json
import os
import re
import resource
import subprocess
import sys
import zipfile

exe, name, cp_file, files_arg, ref, rel, out, timer = sys.argv[1:9]
out_classes = os.path.join(out, "o")
log_path = os.path.join(out, "log")
stat_path = os.path.join(out, "stat")
cp_arg_path = os.path.join(out, "cp.arg")

cmd = [exe, "--verbose", "-nowarn", "-proc:none", "--release", rel]
if os.path.isfile(cp_file):
    with open(cp_file, encoding="utf-8") as fh:
        cp_val = fh.read().strip().replace("\r", "").replace("\n", "")
    if cp_val:
        if cp_val.startswith("@") or any(ch.isspace() or ch in ('"', "'", "\\", "#") for ch in cp_val):
            cp_val = '"' + cp_val.replace("\\", "\\\\").replace('"', '\\"') + '"'
        with open(cp_arg_path, "w", encoding="utf-8") as fh:
            fh.write("-cp\n" + cp_val + "\n")
        cmd.append("@" + cp_arg_path)
cmd.extend(["-d", out_classes, "@" + files_arg])

env = dict(os.environ, REDEYE_TRACE="1")
instr_g = None
cpu_s = None
rss_mb = None

with open(log_path, "wb") as log_fh:
    if timer == "perf":
        wrapped = ["perf", "stat", "-e", "instructions", "-x", ",", "-o", stat_path, "--", *cmd]
    elif timer == "gtime":
        wrapped = ["/usr/bin/time", "-v", "-o", stat_path, "--", *cmd]
    elif timer == "bsdtime":
        wrapped = ["/usr/bin/time", "-l", *cmd]
    else:
        wrapped = cmd

    proc = subprocess.Popen(wrapped, stdout=log_fh, stderr=subprocess.STDOUT, env=env)
    _pid, _status, ru = os.wait4(proc.pid, 0)
    rc = os.waitstatus_to_exitcode(_status)
    proc.returncode = rc

cpu_s = ru.ru_utime + ru.ru_stime
rss_mb = ru.ru_maxrss / (1024.0 * 1024.0 if sys.platform == "darwin" else 1024.0)

log_txt = open(log_path, encoding="utf-8", errors="replace").read()
if timer == "perf" and os.path.isfile(stat_path):
    st = open(stat_path, encoding="utf-8", errors="replace").read()
    for line in st.splitlines():
        parts = line.split(",")
        if len(parts) >= 3 and "instructions" in parts[2]:
            raw = parts[0].strip()
            if raw.isdigit():
                instr_g = int(raw) / 1e9
            break
elif timer == "gtime" and os.path.isfile(stat_path):
    st = open(stat_path, encoding="utf-8", errors="replace").read()
    mu = re.search(r"User time \(seconds\):\s*([\d.]+)", st)
    ms = re.search(r"System time \(seconds\):\s*([\d.]+)", st)
    mr = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", st)
    if mu and ms:
        cpu_s = float(mu.group(1)) + float(ms.group(1))
    if mr:
        rss_mb = int(mr.group(1)) / 1024.0
elif timer == "bsdtime":
    mi = re.search(r"(\d+)\s+instructions", log_txt)
    mu = re.search(r"([\d.]+)\s+user", log_txt)
    ms = re.search(r"([\d.]+)\s+sys", log_txt)
    mr = re.search(r"(\d+)\s+maximum resident set size", log_txt)
    if mi:
        instr_g = int(mi.group(1)) / 1e9
    if mu and ms:
        cpu_s = float(mu.group(1)) + float(ms.group(1))
    if mr:
        rss_mb = int(mr.group(1)) / (1024.0 * 1024.0)

tiers = [
    m.group(1)
    for m in re.finditer(r"tier=([A-Z][^\r\n]*)", log_txt)
    if "reason" not in m.group(1)
]
tier = tiers[-1][:30] if tiers else f"rc={rc}"

def tree(root):
    res = {}
    if not os.path.isdir(root):
        return res
    for dirpath, _dirnames, filenames in os.walk(root):
        for fn in filenames:
            if fn.endswith(".class"):
                full = os.path.join(dirpath, fn)
                with open(full, "rb") as fh:
                    res[os.path.relpath(full, root)] = fh.read()
    return res

if ref.endswith(".jar"):
    with zipfile.ZipFile(ref) as zf:
        want = {k: zf.read(k) for k in zf.namelist() if k.endswith(".class")}
else:
    want = tree(ref)

got = tree(out_classes)
differ = sum(want[k] != got.get(k) for k in want)
extra = sum(k not in want for k in got)
instr_s = f"{instr_g:8.2f} G" if instr_g is not None else "     n/a  "
label = os.path.basename(exe)
print(
    f"{label:16} {name:22} {instr_s}  {cpu_s:6.2f} s  {rss_mb:6.1f} MB  "
    f"{tier:24} classes {len(want):5} differ {differ:4} extra {extra:4}",
    flush=True,
)
PY
}

REPOS="${PQ_REPOS-jackson-databind commons-collections jsoup gson netty commons-io}"
GCJ_DIR_PATH="${GCJ_DIR:-$WORK/gcj}"
GCJ_REF="$GCJ_DIR_PATH/ref17"
DF_CP="$GCJ_DIR_PATH/prof/df.cp"
DF_FILES="$GCJ_REF/java-dialogflow__proto-google-cloud-dialogflow-v2.files"
DF_JAR="$GCJ_REF/java-dialogflow__proto-google-cloud-dialogflow-v2.jar"
CORPUS_CP="$WORK/corpus/cp"

for e in "$@"; do
    if [ -f "$DF_CP" ] && [ -f "$DF_FILES" ] && [ -f "$DF_JAR" ]; then
        one "$e" dialogflow "$DF_CP" "$DF_FILES" "$DF_JAR" 17
    fi
    for r in $REPOS; do
        r_dir="$WORK/corpus/out/$r"
        if [ ! -f "$r_dir/files" ] || [ ! -d "$r_dir/ref" ]; then
            echo "pq.sh: skipping $r (missing $r_dir/files or $r_dir/ref)" >&2
            continue
        fi
        rel="17"
        if [ -f "$r_dir/ref.json" ]; then
            rel="$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1])).get("rel",17))' "$r_dir/ref.json")"
        fi
        one "$e" "$r" "$CORPUS_CP" "$r_dir/files" "$r_dir/ref" "$rel"
    done
done
