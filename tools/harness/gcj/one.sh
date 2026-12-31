#!/bin/zsh
# one.sh EXE MODULE [REL]: each source file of a module alone, the module's own classes on the class path: refused files and reasons
G=$REDEYE_WORK/gcj; cd $G; export JAVA_HOME=$HOME/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home; r=${3:-17}; n=${2//\//__}; o=out/one$$
cp=$(python3 -I - $2 $r <<'P'
import sys
m,r=sys.argv[1:3]; src=open('$REDEYE_WORK/gcj/bin/run2.py').read().split("if __name__")[0]; sys.argv=['x']; exec(src); print(cpath(m,int(r))+':'+jar(m,int(r)))
P
)
for f in $(cat ref$r/$n.files); do REDEYE_TRACE=1 $1 --verbose -nowarn -proc:none --release $r -cp "$cp" -d $o $f 2>&1 | grep -- '-> Normal' | sed "s|$G/repo/$2/||"; done; rm -rf $o
