#!/usr/bin/env bash
# Shared environment helpers for tools/corpus/gcj/*.sh.

gcj_work_dir() {
    printf '%s\n' "${REDEYE_WORK:-$HOME/redeye-work}"
}

gcj_root_dir() {
    local work
    work="$(gcj_work_dir)"
    printf '%s\n' "${GCJ_DIR:-$work/gcj}"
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
    if [ -n "${JAVA_HOME:-}" ] && [ -x "$JAVA_HOME/bin/javac" ]; then
        printf '%s\n' "$JAVA_HOME"
        return 0
    fi
    local cand
    for cand in \
        "$HOME"/.local-jdks/*/Contents/Home \
        "$HOME"/.local-jdks/*/*/Contents/Home \
        "$HOME"/.local-jdks/* \
        /Library/Java/JavaVirtualMachines/*/Contents/Home \
        /usr/lib/jvm/*; do
        if [ -f "$cand/release" ] && [ -x "$cand/bin/javac" ]; then
            if grep -q '^JAVA_VERSION="24' "$cand/release" 2>/dev/null; then
                printf '%s\n' "$cand"
                return 0
            fi
        fi
    done
    for cand in \
        "$HOME"/.local-jdks/*/Contents/Home \
        "$HOME"/.local-jdks/*/*/Contents/Home \
        "$HOME"/.local-jdks/* \
        /Library/Java/JavaVirtualMachines/*/Contents/Home \
        /usr/lib/jvm/*; do
        if [ -f "$cand/release" ] && [ -x "$cand/bin/javac" ]; then
            printf '%s\n' "$cand"
            return 0
        fi
    done
    if command -v javac >/dev/null 2>&1; then
        python3 -I -c 'import os,shutil; print(os.path.dirname(os.path.dirname(os.path.realpath(shutil.which("javac")))))'
        return 0
    fi
    echo "gcj harness: could not locate JDK (set JAVA_HOME)" >&2
    return 1
}

gcj_write_cp_argfile() {
    local argfile="$1"
    local cp_file="$2"
    python3 -I - "$argfile" "$cp_file" <<'PY'
import pathlib, sys
argfile, cp_file = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
cp = cp_file.read_text(encoding="utf-8").strip().replace("\n", "")
argfile.parent.mkdir(parents=True, exist_ok=True)
if any(ch in cp for ch in (" ", "\t", '"', "'", "\\")):
    cp = '"' + cp.replace("\\", "\\\\").replace('"', '\\"') + '"'
argfile.write_text(f"-cp\n{cp}\n", encoding="utf-8")
PY
}
