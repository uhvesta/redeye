#!/usr/bin/env python3 -I
"""cmp.py EXE RELEASE DIR...: each .java file alone: javac 24 against redeye; accept/reject, classes byte for byte, output if they differ."""
import sys,os,glob,subprocess,shutil,collections,concurrent.futures as cf
S='$REDEYE_WORK'; J=os.environ.get('REL_JDK') or os.path.expanduser('~/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home'); exe,rel=sys.argv[1:3]
def t(d): return {x:open(f'{d}/{x}','rb').read() for x in os.listdir(d)} if os.path.isdir(d) else {}
def go(d,n):
    try: r=subprocess.run([J+'/bin/java','-cp',d,n],capture_output=True,timeout=60); return r.returncode,r.stdout,r.stderr[:300]
    except subprocess.TimeoutExpired: return 'timeout',b'',b''
def one(f):
    n=os.path.basename(f)[:-5]; w=f'{S}/neon/w/{rel}/{n}'; shutil.rmtree(w,ignore_errors=True); os.makedirs(w)
    c=['-proc:none','-nowarn','--release',rel,f]
    p=subprocess.run([J+'/bin/javac','-d',w+'/a',*c],capture_output=True,text=True); q=subprocess.run([exe,'--verbose','-d',w+'/b',*c],env=dict(os.environ,JAVA_HOME=J,REDEYE_TRACE='1'),capture_output=True,text=True)
    why=[l.split('Normal: ')[1][-140:] for l in q.stderr.split('\n') if '-> Normal' in l]; native='tier=Hottest\n' in q.stderr+'\n'
    if p.returncode or q.returncode: return n,'both reject' if p.returncode and q.returncode else 'ACCEPTS WRONGLY' if p.returncode else 'REJECTS WRONGLY',(p.stderr+q.stderr)[:300]
    if not native: return n,'javac',(why or ['partly'])[0]
    a,b=t(w+'/a'),t(w+'/b')
    if a==b: shutil.rmtree(w,ignore_errors=True); return n,'identical',''
    x,y=go(w+'/a',n),go(w+'/b',n)
    return n,'differs, same output' if x[:2]==y[:2] else 'WRONG CODE',' '.join(sorted(k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)))[:120]+('' if x[:2]==y[:2] else ' '+repr(y[2][:160]))
fs=sorted(f for d in sys.argv[3:] for f in glob.glob(d+'/*.java')); c=collections.Counter()
with cf.ThreadPoolExecutor(2) as ex:
    for n,s,m in ex.map(one,fs):
        c[s]+=1
        if s!='identical': print(f'{n:14} {s:22} {m}',flush=True)
print(dict(c))
