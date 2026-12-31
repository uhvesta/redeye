#!/usr/bin/env python3 -I
"""rd.py EXE [REPO...]: the redeye command against javac's reference output; tier, time, differences."""
import os,sys,json,subprocess,time,shutil,hashlib,glob
exec(open('$REDEYE_WORK/corpus/bin/corpus.py').read().split('def sources(')[0])
exe=sys.argv[1]; names=sys.argv[2:] or sorted(os.listdir(OUT)); cp=open('$REDEYE_WORK/corpus/cp').read().strip()
def tree(d):
    r={}
    for a,_,fs in os.walk(d):
        for f in fs: p=os.path.join(a,f); r[p[len(d):]]=hashlib.sha1(open(p,'rb').read()).digest()
    return r
tot=dict(repos=0,hottest=0,identical=0,mixed=0,mixed_identical=0,files_native=0,files_javac=0)
for n in names:
    o=f'{OUT}/{n}'
    try: i=json.load(open(o+'/ref.json'))
    except OSError: continue
    if not i['files']: continue
    d=o+'/rd'; shutil.rmtree(d,ignore_errors=True)
    env=dict(os.environ,JAVA_HOME=J,REDEYE_TRACE='1'); t=time.time()
    r=subprocess.run([exe,'--verbose','-nowarn','-proc:none','--release',str(i['rel']),'-cp',cp,'-d',d,'@'+o+'/files'],env=env,capture_output=True,cwd=o)
    t=time.time()-t; err=r.stderr.decode('utf-8','replace')
    tier=[l.split('tier=')[1] for l in err.splitlines() if l.startswith('[redeye] tier=') and 'reason=' not in l]
    why=[l for l in err.splitlines() if '-> Normal' in l]
    a,b=tree(o+'/ref'),tree(d); diff=[k for k in a if a[k]!=b.get(k)]; extra=[k for k in b if k not in a]
    m=','.join(tier).startswith('Hottest+'); tot['mixed']+=m; tot['mixed_identical']+=m and not diff and not extra; k=int(tier[0].rsplit('=',1)[1]) if m else 0 if tier==['Hottest'] else i['files']; tot['files_javac']+=k; tot['files_native']+=i['files']-k
    tot['repos']+=1; h=tier==['Hottest']; tot['hottest']+=h; tot['identical']+=h and not diff and not extra
    print(f"{n:28} rc={r.returncode} {','.join(tier):8} files={i['files']:5} {t:6.2f}s differ={len(diff)} extra={len(extra)} {(why or [''])[0].replace(os.path.realpath('/tmp'),'')[-130:]}",flush=True)
print(tot)
