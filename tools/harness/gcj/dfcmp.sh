SP=$REDEYE_WORK; cd $SP/gcj; export JAVA_HOME=~/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home; N=java-dialogflow__proto-google-cloud-dialogflow-v2; O=$SP/gcj/prof/dfver
REDEYE_TRACE=1 $SP/incwork/redeye-9 --verbose -nowarn -proc:none --release 17 -cp "$(cat prof/df.cp)" -d $O @$SP/gcj/ref17/$N.files 2>&1 | grep -E 'tier=[A-Z][a-z]*$|Normal|native=' | head -5
python3 -I - $O ref17/$N.jar <<'P'
import sys,os,zipfile
o,j=sys.argv[1:]; z=zipfile.ZipFile(j); a={n:z.read(n) for n in z.namelist() if n.endswith('.class')}
b={os.path.relpath(os.path.join(d,f),o):open(os.path.join(d,f),'rb').read() for d,_,fs in os.walk(o) for f in fs if f.endswith('.class')}
print('javac',len(a),'redeye',len(b),'identical',sum(a[k]==b.get(k) for k in a),'differ',[k for k in a if a[k]!=b.get(k)][:5],'extra',[k for k in b if k not in a][:3])
P
