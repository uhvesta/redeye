#!/bin/zsh
# inc-pin.sh DIR REV: points DIR at REV of the engine and builds redeye there.
set -e; SP=$REDEYE_WORK; cd $1; REV=$(git -C $SP/pf-lead-ls rev-parse $2)
sed -i '' -E "s/rev: \"[0-9a-f]{40}\"/rev: \"$REV\"/; s/, \.Process, \.Stdio, \.Net\]/]/" */package.blood
export BLOOD_PKG_ALLOW_LOCAL=1
$SP/bb.sh pkg lock 2>&1 | tail -3; $SP/bb.sh pkg fetch 2>&1 | tail -3; mkdir -p build
time $SP/bb.sh build redeye.main --symbols -o build/redeye ${3:-} 2>&1 | tail -30
