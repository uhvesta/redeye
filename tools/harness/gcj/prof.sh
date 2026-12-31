#!/bin/zsh
# prof.sh EXE NAME CPFILE FILES [SECONDS]: run redeye at 17 under sample
G=$REDEYE_WORK/gcj; cd $G
export JAVA_HOME=$HOME/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home
(REDEYE_TRACE=1 /usr/bin/time -l $1 --verbose -nowarn -proc:none --release 17 -cp "$(cat $3)" -d prof/$2.o @$4 > prof/$2.log 2>&1 &)
for i in 1 2 3 4 5 6 7 8 9 10; do sleep 0.05; P=$(pgrep -f -- "^$1 --verbose.*prof/$2.o" | tail -1); [ -n "$P" ] && break; done
sample $P ${5:-60} 2 -mayDie -file prof/$2.sample >/dev/null 2>&1
while pgrep -f -- "--verbose.*prof/$2.o" >/dev/null; do sleep 1; done; rm -rf prof/$2.o; grep -E 'real|maximum res|instructions|Normal' prof/$2.log | cut -c1-200 | head
