#!/usr/bin/env bash
# Shared environment helpers for tools/corpus/gcj/*.sh.

gcj_work_dir() {
    printf '%s\n' "${REDEYE_WORK:-$HOME/redeye-work}"
}

gcj_root_dir() {
    local work raw
    work="$(gcj_work_dir)"
    raw="${GCJ_DIR:-$work/gcj}"
    python3 -I -c 'import os,sys; print(os.path.abspath(sys.argv[1]))' "$raw"
}

gcj_repo_dir() {
    local g
    g="$(gcj_root_dir)"
    if [ -n "${GCJ_REPO:-}" ]; then
        printf '%s\n' "$GCJ_REPO"
    elif [ -d "$g/google-cloud-java" ]; then
        printf '%s\n' "$g/google-cloud-java"
    else
        printf '%s\n' "$g/repo"
    fi
}

gcj_detect_java_home() {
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
    echo "gcj harness: could not locate JDK (set JAVA_HOME)" >&2
    return 1
}

# External gp-f is not checked into this repository and expects cp as a single
# positional argv element ([gp, java_home, cp, rel, out_dir, files...]).
# @argfile support is unverified, so guard Linux MAX_ARG_STRLEN (128 KiB).
gcj_check_gp_cp_limit() {
    local cp="$1"
    local gp="${2:-gp-f}"
    if [ "$(uname -s)" = "Linux" ]; then
        local cp_bytes
        cp_bytes="$(printf '%s' "$cp" | wc -c)"
        if [ "$cp_bytes" -ge 131072 ]; then
            echo "$gp: classpath is ${cp_bytes} bytes (>= Linux MAX_ARG_STRLEN 131072); external gp-f takes cp as a single argv element (no verified @argfile support)" >&2
            return 1
        fi
    fi
}

gcj_write_cp_argfile() {
    local argfile="$1"
    local cp_file="$2"
    local empty_dir
    empty_dir="$(gcj_work_dir)/empty"
    python3 -I - "$argfile" "$cp_file" "$empty_dir" <<'PY'
import pathlib, sys
argfile, cp_file, empty_dir = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
cp = cp_file.read_text(encoding="utf-8").strip().replace("\r", "").replace("\n", "")
if not cp:
    empty_dir.mkdir(parents=True, exist_ok=True)
    cp = str(empty_dir)
argfile.parent.mkdir(parents=True, exist_ok=True)
if cp.startswith("@") or any(ch.isspace() or ch in ('"', "'", "\\", "#") for ch in cp):
    cp = '"' + cp.replace("\\", "\\\\").replace('"', '\\"') + '"'
argfile.write_text(f"-cp\n{cp}\n", encoding="utf-8")
PY
}
