#!/usr/bin/env bash
# one.sh EXE MODULE [REL]: compile each source file of a module alone against the module jar.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=_env.sh
source "$HERE/_env.sh"
EXE="$1"
MOD="$2"
r="${3:-17}"
G="$(gcj_root_dir)"
REPO="$(gcj_repo_dir)"
J="$(gcj_detect_java_home)"
export JAVA_HOME="$J"
n="${MOD//\//__}"
o="$G/out/one$$"
mkdir -p "$o"
trap 'rm -rf "$o"' EXIT

python3 -I - "$HERE" "$MOD" "$r" > "$o/cp.txt" <<'PY'
import sys
here, mod, rel = sys.argv[1:4]
sys.path.insert(0, here)
import run2
print(run2.cpath(mod, int(rel)) + ":" + run2.jar(mod, int(rel)))
PY
gcj_write_cp_argfile "$o/cp.arg" "$o/cp.txt"

if [ -e "$EXE" ]; then
    EXE="$(python3 -I -c 'import os,sys; print(os.path.abspath(sys.argv[1]))' "$EXE")"
fi

cd "$G"
while IFS= read -r f; do
    [ -n "$f" ] || continue
    REDEYE_TRACE=1 "$EXE" --verbose -nowarn -proc:none --release "$r" "@$o/cp.arg" -d "$o/cls" "$f" 2>&1 \
        | grep -- '-> Normal' | sed "s|$REPO/$MOD/||" || true
done < "$G/ref$r/$n.files"
