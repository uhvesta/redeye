#!/bin/bash
# cand.sh REV NAME: builds redeye from SP/wire on engine REV as SP/NAME, then compares the 185 repositories into SP/NAME.txt
SP=$REDEYE_WORK; set -e; cd $SP/merge; REV=$(git -C $SP/ls rev-parse $1)
sed -i '' -E "s/rev: \"[0-9a-f]{40}\"/rev: \"$REV\"/" */package.blood
export BLOOD_PKG_ALLOW_LOCAL=1; $SP/bb.sh pkg lock >/dev/null 2>&1; $SP/bb.sh pkg fetch > /dev/null 2>&1
$SP/bb.sh build redeye.main -o build/redeye 2>&1 | grep -E '^error|ok: built'; cp build/redeye $SP/$2
$SP/slot python3 $SP/rd.py $SP/$2 > $SP/$2.txt 2>&1; tail -1 $SP/$2.txt; grep -vE 'differ=0 +extra=0' $SP/$2.txt | cut -c1-140 | head -30
