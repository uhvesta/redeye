#!/usr/bin/env bash
# quick.sh EXE [RELEASE]: run quick.txt google-cloud-java modules through a redeye build against cached javac classes.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=_env.sh
source "$HERE/_env.sh"
SP="$(gcj_work_dir)"
G="$(gcj_root_dir)"
E="$(python3 -I -c 'import os,sys; print(os.path.abspath(sys.argv[1]))' "$1")"
E_NAME="$(basename "$E")"
r="${2:-17}"
o="quick-${E_NAME}-${r}.jsonl"
cd "$G"
rm -f "$o"
if [ -x "$SP/slot" ]; then
    LIMIT=100000 "$SP/slot" python3 -I "$HERE/run2.py" rd "$E" "$o" quick.txt "$r" \
        | grep -v '^ref' | sed 's/ | / /; s/^[^ ]*\///' || true
else
    LIMIT=100000 python3 -I "$HERE/run2.py" rd "$E" "$o" quick.txt "$r" \
        | grep -v '^ref' | sed 's/ | / /; s/^[^ ]*\///' || true
fi
python3 -I "$HERE/sum.py" "$o" "$r" | head -2
