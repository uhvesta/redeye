#!/bin/zsh
# batch.sh ARGS: run2.py ARGS in batches, each holding one slot of the machine
SP=$REDEYE_WORK; cd $SP/gcj
while :; do $SP/slot python3 -I bin/run2.py "$@"; r=$?; [ $r = 7 ] || exit $r; sleep 5; done
