#!/bin/bash
# dd.sh REPO [N]: javap differences of the classes that rd.py found different
SP=$REDEYE_WORK; J=~/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home/bin; cd $SP/corpus/out/$1 || exit
diff -rq ref rd | grep '^Files' | head -${2:-3} | while read -r _ a _ b _; do echo "== $1 $a"; n() { "$J/javap" -v -p "$1" | sed -E 's/#[0-9]+(, *[0-9]+)?/#/g' | grep -vE '^ *# = |SHA-256|Last mod|Classfile|^Constant pool'; }; diff <(n "$a") <(n "$b") | head -14; done
