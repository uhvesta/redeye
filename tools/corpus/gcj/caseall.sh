#!/usr/bin/env bash
# caseall.sh EXE [RELS]: run every case under $GCJ_DIR/cases through a redeye executable.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=_env.sh
source "$HERE/_env.sh"
EXE="$1"
RELS_STR="${2:-17}"
read -r -a RELS_ARR <<< "$RELS_STR"
G="$(gcj_root_dir)"
J="$(gcj_detect_java_home)"
export JAVA_HOME="$J"
T="$G/casetmp/all"
rm -rf "$T"

for d in "$G"/cases/[0-9]*; do
    [ -d "$d" ] || continue
    c="$(basename "$d")"
    for r in "${RELS_ARR[@]}"; do
        mkdir -p "$T/$c/lib" "$T/$c/ref$r" "$T/$c/rd$r"
        if [ -d "$d/lib" ]; then
            "$J/bin/javac" -nowarn -proc:none --release 8 -d "$T/$c/lib" "$d"/lib/*.java 2>/dev/null || true
        fi
        printf '%s\n' "$T/$c/lib" > "$T/$c/cp.txt"
        gcj_write_cp_argfile "$T/$c/cp.arg" "$T/$c/cp.txt"
        for f in "$d"/*.java; do
            [ -f "$f" ] || continue
            n="$(basename "$f" .java)"
            "$J/bin/javac" -nowarn -proc:none --release "$r" "@$T/$c/cp.arg" -d "$T/$c/ref$r/$n" "$f" 2>/dev/null || true
            REDEYE_TRACE=1 "$EXE" --verbose -nowarn -proc:none --release "$r" "@$T/$c/cp.arg" -d "$T/$c/rd$r/$n" "$f" > "$T/$c/$n.log" 2>&1 || true
            t="$(grep -E '^\[redeye\] tier=' "$T/$c/$n.log" | grep -v reason= | tail -1 || true)"
            if [ "$t" != "[redeye] tier=Hottest" ]; then
                s="REFUSED $(grep -m1 -- '-> Normal' "$T/$c/$n.log" | sed 's/.*java: //' || true)"
            elif diff -rq "$T/$c/ref$r/$n" "$T/$c/rd$r/$n" >/dev/null; then
                s="same"
            else
                s="DIFFERENT"
            fi
            echo "$c/$n r$r $s"
        done
    done
done
