#!/usr/bin/env bash
# batch.sh ARGS: run2.py ARGS in batches, each holding one slot when $REDEYE_WORK/slot exists.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=_env.sh
source "$HERE/_env.sh"
SP="$(gcj_work_dir)"
G="$(gcj_root_dir)"
cd "$G"
while :; do
    r=0
    if [ -x "$SP/slot" ]; then
        "$SP/slot" python3 -I "$HERE/run2.py" "$@" || r=$?
    else
        python3 -I "$HERE/run2.py" "$@" || r=$?
    fi
    [ "$r" -eq 7 ] || exit "$r"
    sleep 5
done
