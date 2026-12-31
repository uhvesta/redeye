#!/bin/bash
# pq.sh EXE...: instructions (1e9), CPU s and equality of classes with javac's, on Dialogflow, common protos and six repositories
SP=$REDEYE_WORK; export JAVA_HOME=~/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home; O=$SP/pq.$$; mkdir -p $O
one() { rm -rf $O/o; REDEYE_TRACE=1 /usr/bin/time -l $1 --verbose -nowarn -proc:none --release 17 -cp "$3" -d $O/o @$4 > $O/log 2>&1; t=$(grep -oE 'tier=[A-Z].*' $O/log | grep -v reason | tail -1 | cut -c6-40)
 python3 -I - $O/log $O/o "$5" "$2" "$t" "$(basename $1)" <<'P'
import sys,os,re,zipfile
l,o,ref,n,t,x=sys.argv[1:]; s=open(l,errors='replace').read(); g=lambda p:float(re.search(p,s)[1])
def tree(d): return {os.path.relpath(os.path.join(a,f),d):open(os.path.join(a,f),'rb').read() for a,_,fs in os.walk(d) for f in fs if f.endswith('.class')}
if ref.endswith('.jar'): z=zipfile.ZipFile(ref); r={k:z.read(k) for k in z.namelist() if k.endswith('.class')}
else: r=tree(ref)
b=tree(o); print(f"{x:12} {n:18} {g(r'(\d+)  instructions')/1e9:8.2f} G  {g(r'([\d.]+) user')+g(r'([\d.]+) sys'):6.2f} s  {t:30} classes {len(r)} differ {sum(r[k]!=b.get(k) for k in r)+sum(k not in r for k in b)}",flush=True)
P
}
R=$SP/gcj/ref17; for e in "$@"; do one $e dialogflow "$(cat $SP/gcj/prof/df.cp)" $R/java-dialogflow__proto-google-cloud-dialogflow-v2.files $R/java-dialogflow__proto-google-cloud-dialogflow-v2.jar
for r in jackson-databind commons-collections jsoup gson netty commons-io; do one $e $r "$(cat $SP/corpus/cp)" $SP/corpus/out/$r/files $SP/corpus/out/$r/ref; done; done; rm -rf $O
