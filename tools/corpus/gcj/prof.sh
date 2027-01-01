#!/usr/bin/env bash
# prof.sh EXE NAME CPFILE FILES [SECONDS]: run redeye at --release 17 under perf (Linux) or sample (macOS).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=_env.sh
source "$HERE/_env.sh"
EXE="$1"
NAME="$2"
CPFILE="$3"
FILES="$4"
SECS="${5:-60}"
G="$(gcj_root_dir)"
J="$(gcj_detect_java_home)"
export JAVA_HOME="$J"

mkdir -p "$G/prof"
rm -rf "$G/prof/$NAME.o"
CP_ARG="$G/prof/$NAME.cp.arg"
gcj_write_cp_argfile "$CP_ARG" "$CPFILE"

if [ -e "$EXE" ]; then
    EXE="$(python3 -I -c 'import os,sys; print(os.path.abspath(sys.argv[1]))' "$EXE")"
fi
if [ -e "$FILES" ]; then
    FILES="$(python3 -I -c 'import os,sys; print(os.path.abspath(sys.argv[1]))' "$FILES")"
fi

cd "$G"
if [ "$(uname -s)" = "Darwin" ] && command -v sample >/dev/null 2>&1; then
    (REDEYE_TRACE=1 /usr/bin/time -l "$EXE" --verbose -nowarn -proc:none --release 17 "@$CP_ARG" -d "$G/prof/$NAME.o" "@$FILES" > "$G/prof/$NAME.log" 2>&1 &)
    P=""
    for _ in $(seq 1 10); do
        sleep 0.05
        P="$(pgrep -f -- "$EXE --verbose.*prof/$NAME.o" | tail -1 || true)"
        [ -n "$P" ] && break
    done
    if [ -n "$P" ]; then
        sample "$P" "$SECS" 2 -mayDie -file "$G/prof/$NAME.sample" >/dev/null 2>&1 || true
    fi
    while pgrep -f -- "--verbose.*prof/$NAME.o" >/dev/null 2>&1; do sleep 1; done
    rm -rf "$G/prof/$NAME.o"
    grep -E 'real|maximum res|instructions|Normal' "$G/prof/$NAME.log" | cut -c1-200 | head || true
elif command -v perf >/dev/null 2>&1 && perf stat -e instructions -- true >/dev/null 2>&1; then
    # Note: perf record -g defaults to frame pointers; pass --call-graph dwarf
    # manually if the binary lacks frame pointers. perf_event_paranoid may allow
    # perf stat while restricting perf record, so surface non-zero exit status.
    pr=0
    REDEYE_TRACE=1 perf record -g -o "$G/prof/$NAME.perf.data" -- \
        "$EXE" --verbose -nowarn -proc:none --release 17 "@$CP_ARG" -d "$G/prof/$NAME.o" "@$FILES" > "$G/prof/$NAME.log" 2>&1 || pr=$?
    rm -rf "$G/prof/$NAME.o"
    grep -E 'tier=|Normal|native=' "$G/prof/$NAME.log" | cut -c1-200 | head || true
    if [ "$pr" -eq 0 ]; then
        echo "perf data: $G/prof/$NAME.perf.data (inspect: perf report -i \"$G/prof/$NAME.perf.data\" --stdio --no-children)"
    else
        echo "perf record exited rc=$pr (see $G/prof/$NAME.log)" >&2
    fi
elif [ -x /usr/bin/time ] && /usr/bin/time --version 2>&1 | grep -qi gnu; then
    REDEYE_TRACE=1 /usr/bin/time -v \
        "$EXE" --verbose -nowarn -proc:none --release 17 "@$CP_ARG" -d "$G/prof/$NAME.o" "@$FILES" > "$G/prof/$NAME.log" 2>&1 || true
    rm -rf "$G/prof/$NAME.o"
    grep -E 'Elapsed|User time|System time|Maximum resident|Normal|tier=' "$G/prof/$NAME.log" | cut -c1-200 | head || true
else
    REDEYE_TRACE=1 "$EXE" --verbose -nowarn -proc:none --release 17 "@$CP_ARG" -d "$G/prof/$NAME.o" "@$FILES" > "$G/prof/$NAME.log" 2>&1 || true
    rm -rf "$G/prof/$NAME.o"
    grep -E 'tier=|Normal|native=' "$G/prof/$NAME.log" | cut -c1-200 | head || true
fi
