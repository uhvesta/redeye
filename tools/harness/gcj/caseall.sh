#!/bin/zsh
# caseall.sh EXE [RELS]: every case through a redeye command: refused (no pure native tier), different or same
G=$REDEYE_WORK/gcj; export JAVA_HOME=$HOME/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home; J=$JAVA_HOME; T=$G/casetmp/all; rm -rf $T
for d in $G/cases/[0-9]*; do c=${d:t}; for r in ${=2:-17}; do mkdir -p $T/$c/{lib,ref$r,rd$r}; [ -d $d/lib ] && $J/bin/javac -nowarn -proc:none --release 8 -d $T/$c/lib $d/lib/*.java 2>/dev/null
 for f in $d/*.java; do n=${f:t:r}; $J/bin/javac -nowarn -proc:none --release $r -cp $T/$c/lib -d $T/$c/ref$r/$n $f 2>/dev/null; REDEYE_TRACE=1 $1 --verbose -nowarn -proc:none --release $r -cp $T/$c/lib -d $T/$c/rd$r/$n $f > $T/$c/$n.log 2>&1
  t=$(grep -E '^\[redeye\] tier=' $T/$c/$n.log | grep -v reason= | tail -1); if [ "$t" != "[redeye] tier=Hottest" ]; then s="REFUSED $(grep -m1 -- '-> Normal' $T/$c/$n.log | sed 's/.*java: //')"; elif diff -rq $T/$c/ref$r/$n $T/$c/rd$r/$n >/dev/null; then s=same; else s=DIFFERENT; fi; echo "$c/$n r$r $s"; done; done; done
