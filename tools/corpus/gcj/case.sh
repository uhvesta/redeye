#!/usr/bin/env bash
# case.sh DIR...: each DIR under $GCJ_DIR/cases holds .java files (and optional lib/*.java).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=_env.sh
source "$HERE/_env.sh"
G="$(gcj_root_dir)"
J="$(gcj_detect_java_home)"
export JAVA_HOME="$J"
T="$G/casetmp"
GP="${GP:-$G/gp-f}"
RELS_STR="${RELS:-8 17 21}"
read -r -a RELS_ARR <<< "$RELS_STR"

for c in "$@"; do
    d="$G/cases/$c"
    echo "=== $c"
    rm -rf "$T/$c"
    mkdir -p "$T/$c/lib"
    if [ -d "$d/lib" ]; then
        mapfile -t lib_fs < <(find "$d/lib" -name '*.java' | sort)
        if [ "${#lib_fs[@]}" -gt 0 ]; then
            "$J/bin/javac" -nowarn -proc:none --release 8 -d "$T/$c/lib" "${lib_fs[@]}" 2>/dev/null || true
        fi
    fi
    cp="$T/$c/lib${CPX:+:$CPX}"
    printf '%s\n' "$cp" > "$T/$c/cp.txt"
    gcj_write_cp_argfile "$T/$c/cp.arg" "$T/$c/cp.txt"
    mapfile -t fs < <(find "$d" -name '*.java' -not -path '*/lib/*' | sort)
    for r in "${RELS_ARR[@]}"; do
        a="$T/$c/ref$r"
        b="$T/$c/rd$r"
        mkdir -p "$a" "$b"
        jr=0
        "$J/bin/javac" -nowarn -proc:none --release "$r" "@$T/$c/cp.arg" -d "$a" "${fs[@]}" > "$T/$c/javac$r.log" 2>&1 || jr=$?
        gr=0
        # External gp-f has no verified @argfile support; cp is passed as a single argv element.
        gcj_check_gp_cp_limit "$cp" "$GP"
        "$GP" "$J" "$cp" "$r" "$b" "${fs[@]}" > "$T/$c/gp$r.log" 2>&1 || gr=$?
        jerr="$(grep -m1 error "$T/$c/javac$r.log" | sed 's/.*error: //' || true)"
        gerr="$(grep -vE '^COMPILED' "$T/$c/gp$r.log" | sed "s|$G/cases/||" | cut -c1-200 | head -3 | tr '\n' ';' || true)"
        echo "release $r: javac rc=$jr $jerr| redeye rc=$gr $gerr"
        while IFS= read -r f; do
            if [ ! -f "$b/$f" ]; then
                echo "   $f: not made"
                continue
            fi
            if ! cmp -s "$a/$f" "$b/$f"; then
                diff_s="$(python3 -I "$HERE/jd.py" "$a/$f" "$b/$f" 400 | grep '^   [-+]' | head -n "${N:-4}" | cut -c1-140 | tr '\n' '|' || true)"
                echo "   $f DIFFERS: $diff_s"
            fi
        done < <(cd "$a" && find . -name '*.class' | sort)
    done
done
