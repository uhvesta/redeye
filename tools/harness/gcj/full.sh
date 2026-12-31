#!/bin/zsh
# full.sh EXE [RELEASE] [GP]: every module of google-cloud-java, smallest first, against javac; resumes where it stopped. Results: full-EXE-RELEASE.jsonl, summary at the end.
# With QUIET=1 the machine is ours: no slot. Otherwise turns of LIMIT (120) seconds.
SP=$REDEYE_WORK; E=${1:a}; cd $SP/gcj; r=${2:-17}; o=full-${1:t}-$r.jsonl
if [ -n "$QUIET" ]; then LIMIT=10000000 python3 -I bin/run2.py rd $E $o all.txt $r $3; else bin/batch.sh rd $E $o all.txt $r $3; fi
python3 bin/sum.py $o $r | tee full-${1:t}-$r.sum; python3 bin/split.py $o $r 100; python3 bin/refs.py $o $r 6
