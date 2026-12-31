#!/usr/bin/env python3 -I
"""rel.py EXE RELEASES REPOS|all [MAXFILES]: the redeye command against javac at other releases. JDK 24, for 25 JDK 25."""
import sys,os,json,subprocess,time,shutil,hashlib,collections,concurrent.futures as cf
S='$REDEYE_WORK'; OUT=S+'/corpus/out'
J24=os.path.expanduser('~/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home'); J25=open(S+'/jdk25').read().strip()
JX=os.environ.get('REL_JDK'); exe,rels,which=sys.argv[1:4]; mx=int(sys.argv[4]) if len(sys.argv)>4 else 10**9; cp=open(S+'/corpus/cp').read()
def tree(d): return {os.path.join(a,f)[len(d):]:hashlib.sha1(open(os.path.join(a,f),'rb').read()).digest() for a,_,fs in os.walk(d) for f in fs}
def one(n,rel):
    o=f'{OUT}/{n}'; J=JX or (J25 if rel==25 else J24); w=f'{S}/rel/{rel}/{n}'; shutil.rmtree(w,ignore_errors=True); os.makedirs(w)
    c=['-nowarn','-proc:none','-encoding','UTF-8','--release',str(rel),'-cp',cp,'@'+o+'/files']
    r=subprocess.run([J+'/bin/javac','-implicit:none',*c,'-d',w+'/a'],capture_output=True,cwd=w)
    q=subprocess.run([exe,'--verbose',*c,'-d',w+'/b'],env=dict(os.environ,JAVA_HOME=J,REDEYE_TRACE='1'),capture_output=True,cwd=w)
    e=q.stderr.decode('utf-8','replace'); tier=[l.split('tier=')[1] for l in e.splitlines() if l.startswith('[redeye] tier=') and 'reason=' not in l]; why=[l[-150:] for l in e.splitlines() if '-> Normal' in l]
    a,b=tree(w+'/a'),tree(w+'/b'); d=sorted(k for k in a if a[k]!=b.get(k)); x=sorted(k for k in b if k not in a)
    if not d and not x: shutil.rmtree(w,ignore_errors=True)
    return n,rel,r.returncode,q.returncode,(tier or ['?'])[0],why[:1],len(a),d,x
names=[n for n in sorted(os.listdir(OUT)) if os.path.exists(f'{OUT}/{n}/ref.json') and 0<json.load(open(f'{OUT}/{n}/ref.json'))['files']<=mx] if which=='all' else which.split(',')
for rel in map(int,rels.split(',')):
    t=collections.Counter()
    with cf.ThreadPoolExecutor(2) as ex:
        for n,rl,jc,rc,tier,why,k,d,x in ex.map(lambda n:one(n,rel),names):
            if (jc==0)!=(rc==0): t['exit differs']+=1; print('EXIT',rel,n,jc,rc,why,flush=True)
            if jc: t['javac fails']+=1; continue
            t['repos']+=1; t[tier.split(' ')[0]]+=1; t['classes']+=k; t['differ']+=len(d); t['extra']+=len(x); t['identical repos']+=not d and not x
            if d or x: print('DIFF',rel,n,tier,len(d),d[:4],x[:2],flush=True)
            if tier.startswith(('Normal','?')): print('WHOLE',rel,n,why,flush=True)
    print('RELEASE',rel,dict(t),flush=True)
