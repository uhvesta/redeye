#!/bin/zsh
# quick.sh EXE [RELEASE]: ten google-cloud-java modules through a redeye build against cached javac classes: CPU seconds, memory, refused files, differing classes
# One slot, one compilation at a time; about 60 CPU seconds with redeye-9.
SP=$REDEYE_WORK; E=${1:a}; cd $SP/gcj; r=${2:-17}; o=quick-${1:t}-$r.jsonl; rm -f $o
LIMIT=100000 $SP/slot python3 -I bin/run2.py rd $E $o quick.txt $r | grep -v '^ref' | sed "s/ | / /; s/^[^ ]*\///"; python3 bin/sum.py $o $r | head -2
