#!/usr/bin/env bash
# full.sh EXE [RELEASE] [GP]: run every module of google-cloud-java against javac (resumable).
# With QUIET=1 runs without slot throttling; otherwise turns of LIMIT (120) seconds.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=_env.sh
source "$HERE/_env.sh"
G="$(gcj_root_dir)"
E="$(python3 -I -c 'import os,sys; print(os.path.abspath(sys.argv[1]))' "$1")"
E_NAME="$(basename "$E")"
r="${2:-17}"
gp="${3:-}"
o="full-${E_NAME}-${r}.jsonl"
cd "$G"
args=(rd "$E" "$o" all.txt "$r")
if [ -n "$gp" ]; then
    args+=("$gp")
fi
if [ -n "${QUIET:-}" ]; then
    LIMIT=10000000 python3 -I "$HERE/run2.py" "${args[@]}"
else
    "$HERE/batch.sh" "${args[@]}"
fi
python3 -I "$HERE/sum.py" "$o" "$r" | tee "full-${E_NAME}-${r}.sum"
python3 -I "$HERE/split.py" "$o" "$r" 100
python3 -I "$HERE/refs.py" "$o" "$r" 6
