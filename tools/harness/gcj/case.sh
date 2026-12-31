#!/bin/zsh
# case.sh DIR...: each DIR under gcj/cases holds .java files (and optional lib/*.java, compiled by javac to the class path); javac 24 against redeye (gp) at 8, 17, 21
G=$REDEYE_WORK/gcj; J=$HOME/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home; T=$G/casetmp; GP=${GP:-$G/gp-f}
for c in "$@"; do d=$G/cases/$c; echo "=== $c"; rm -rf $T/$c; mkdir -p $T/$c/lib
 [ -d $d/lib ] && $J/bin/javac -nowarn -proc:none --release 8 -d $T/$c/lib $(find $d/lib -name '*.java') 2>/dev/null
 cp=$T/$c/lib${CPX:+:$CPX}; fs=($(find $d -name '*.java' -not -path '*/lib/*'))
 for r in ${=RELS:-8 17 21}; do
  a=$T/$c/ref$r; b=$T/$c/rd$r; mkdir -p $a $b
  $J/bin/javac -nowarn -proc:none --release $r -cp $cp -d $a $fs > $T/$c/javac$r.log 2>&1; jr=$?
  $GP $J "$cp" $r $b $fs > $T/$c/gp$r.log 2>&1; gr=$?
  echo "release $r: javac rc=$jr $(grep -m1 error $T/$c/javac$r.log | sed 's/.*error: //')| redeye rc=$gr $(grep -vE '^COMPILED' $T/$c/gp$r.log | sed "s|$G/cases/||" | cut -c1-200 | head -3 | tr '\n' ';')"
  for f in $(cd $a; find . -name '*.class' | sort); do [ -f $b/$f ] || { echo "   $f: not made"; continue }; cmp -s $a/$f $b/$f || { echo "   $f DIFFERS: $(python3 -I $G/bin/jd.py $a/$f $b/$f 400 | grep '^   [-+]' | head -${N:-4} | cut -c1-140 | tr '\n' '|')"; }; done
 done; done
