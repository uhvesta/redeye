"""run2.py ref LIST [RELS] | run2.py rd EXE OUT.jsonl LIST [RELS] [GP]
ref: javac reference jars (dependencies too), kept in ref<REL>/, with CPU seconds and memory. rd: redeye against them.
Run it through bin/batch.sh, which holds a slot for LIMIT seconds at a time; exit code 7 = more to do. Dependencies are the reference jars of the same release."""
import sys,os,json,subprocess,shutil,re,zipfile,hashlib,time
SP='$REDEYE_WORK'; G=SP+'/gcj'; J='$HOME/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home'
plan=json.load(open(G+'/plan.json')); nm=lambda m:m.replace('/','__'); rb=lambda p:open(p,'rb').read()
T0=time.time(); LIMIT=int(os.environ.get('LIMIT','120'))
def more():
    if time.time()-T0>LIMIT: sys.exit(7)
OUT=f'{G}/out/{os.getpid()}'; import atexit; atexit.register(lambda:shutil.rmtree(OUT,ignore_errors=True))
DAMAGED=('java-chronicle/proto-google-cloud-chronicle-v1','java-backstory/proto-google-cloud-backstory')
def timed(cmd,cwd):
    r=subprocess.run(['/usr/bin/time','-l']+cmd,capture_output=True,cwd=cwd,env=dict(os.environ,JAVA_HOME=J,REDEYE_TRACE='1'))
    e=r.stderr.decode('utf8','replace'); u=re.search(r'([\d.]+) real\s+([\d.]+) user\s+([\d.]+) sys',e); g=lambda p:(lambda x:int(x[1]) if x else 0)(re.search(r'(\d+)\s+'+p,e))
    return r.returncode,(e[:u.start()] if u else e),r.stdout.decode('utf8','replace'),dict(s=float(u[1]) if u else 0,cpu=round(float(u[2])+float(u[3]),2) if u else 0,rss=g('maximum resident')>>20,foot=g('peak memory foot')>>20)
def tree(d): return {os.path.relpath(os.path.join(a,f),d):os.path.join(a,f) for a,_,fs in os.walk(d) for f in fs}
def deps(m): return [x[1:] for x in plan[m].get('cp',[])+plan[m].get('pp',[]) if x[0]=='@']
def jar(m,r): return f'{G}/ref{r}/{nm(m)}.jar'
def cpath(m,r): return ':'.join(jar(x[1:],r) if x[0]=='@' else x for x in plan[m]['cp']) or G+'/none'
def sources(m,r):
    p=plan[m]; L=sorted(os.path.join(a,f) for a,_,fs in os.walk(f"{G}/repo/{m.split('#')[0]}/{p['src']}") for f in fs if f.endswith('.java') and f!='module-info.java')
    if any(b'auto.value' in rb(x) or b'auto.service' in rb(x) or b'openjdk.jmh' in rb(x) for x in L):
        d=f'{G}/gen{r}/{nm(m)}'; os.makedirs(f'{G}/gen{r}',exist_ok=True)
        if not os.path.isdir(d):
            t=OUT+'/gen'; shutil.rmtree(t,ignore_errors=True); os.makedirs(t); open(OUT+'/files','w').write('\n'.join(L)); cp=cpath(m,r)
            pp=[jar(x[1:],r) if x[0]=='@' else x for x in p['pp']] or cp.split(':')
            rc,e,o,_=timed([J+'/bin/javac','-nowarn','-proc:only','--release',str(r),'-cp',cp,'-processorpath',':'.join(pp),'-s',t,'-d',t,'@'+OUT+'/files'],G)
            open(f'{G}/logs/gen.{nm(m)}','w').write(e); 
            if rc==0: shutil.move(t,d)
            else: d=t
        L+=sorted(os.path.join(a,f) for a,_,fs in os.walk(d) for f in fs if f.endswith('.java'))
    return L
def ref(m,r,asked=True):
    meta=f'{G}/ref{r}/{nm(m)}.json'
    if os.path.exists(meta): return json.load(open(meta))
    more()
    os.makedirs(f'{G}/ref{r}',exist_ok=True); p=plan[m]; q=dict(m=m,rel=r,ok=False)
    def end():
        json.dump(q,open(meta+'.tmp','w')); os.rename(meta+'.tmp',meta); print('ref',r,m,q.get('skip') or '',q.get('files'),q.get('classes'),q.get('javac'),(q.get('missing') or '') if not q['ok'] else '',(q.get('err') or [''])[0],flush=True); return q
    if 'error' in p: q['skip']=p['error']; return end()
    if m in DAMAGED: q['skip']='damaged checkout'; return end()
    if p['rel']>r: q['skip']=f"pom asks for {p['rel']}"; return end()
    miss=[d for d in deps(m) if d in plan and not ref(d,r,False)['ok']]
    if miss or p['miss']: q['missing']=miss+p['miss']
    L=sources(m,r); q['files']=len(L); q['bytes']=sum(os.path.getsize(x) for x in L)
    if not L: q['skip']='no sources'; return end()
    d=OUT+'/ref'; shutil.rmtree(d,ignore_errors=True); os.makedirs(OUT,exist_ok=True); F=f'{G}/ref{r}/{nm(m)}.files'; open(F,'w').write('\n'.join(L))
    rc,e,o,t=timed([J+'/bin/javac','-nowarn','-proc:none','--release',str(r),'-cp',cpath(m,r),'-d',d,'@'+F],G); q['javac']=t
    if rc: q['err']=[l.replace(G+'/repo/'+m.split('#')[0]+'/','')[:200] for l in e.splitlines() if 'error' in l][:4]; return end()
    T=tree(d); q['classes']=len(T)
    with zipfile.ZipFile(jar(m,r)+'.tmp','w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
        for k,f in sorted(T.items()): z.write(f,k)
    os.rename(jar(m,r)+'.tmp',jar(m,r)); shutil.rmtree(d,ignore_errors=True); q['ok']=True; return end()
def rd(exe,out,m,r,gp):
    q=ref(m,r); v=dict(m=m,rel=r,files=q.get('files'),bytes=q.get('bytes'),javac=q.get('javac'),classes=q.get('classes'))
    if not q['ok']: v['skip']=q.get('skip') or 'javac fails: '+str(q.get('err')); return v
    F=f'{G}/ref{r}/{nm(m)}.files'; b=OUT+'/rd'; shutil.rmtree(b,ignore_errors=True); Z=zipfile.ZipFile(jar(m,r)); names=Z.namelist()
    def cmp(d,tag):
        M=tree(d); dif=[k for k in M if k not in Z.NameToInfo or rb(M[k])!=Z.read(k)]
        for k in dif[:40]:
            for s,data in(('ref',Z.read(k) if k in Z.NameToInfo else None),('rd',rb(M[k]))):
                if data is not None: z=f'{G}/diffs/{os.path.basename(out)}/{tag}{r}/{nm(m)}/{s}/{k}'; os.makedirs(os.path.dirname(z),exist_ok=True); open(z,'wb').write(data)
        return M,dif
    rc,e,o,t=timed([exe,'--verbose','-nowarn','-proc:none','--release',str(r),'-cp',cpath(m,r),'-d',b,'@'+F],G); L=e.splitlines()
    tier=','.join(l.split('tier=')[1] for l in L if l.startswith('[redeye] tier=') and 'reason=' not in l)
    open(f'{G}/logs/{os.path.basename(out)}.{nm(m)}.{r}','w').write((e+'\n'+o)[:2000000]); M,dif=cmp(b,'')
    v.update(rd=t,rc=rc,tier=tier,why=[l.replace(G+'/repo/','')[:400] for l in L if '-> Normal' in l][:50],differ=len(dif),dif=dif[:3000],absent=sum(k not in M for k in names),refused=[])
    if gp and tier!='Hottest':
        b=OUT+'/gp'; shutil.rmtree(b,ignore_errors=True); S=[os.path.relpath(x,G) for x in open(F).read().split('\n')]; rc,e,o,t=timed([gp,J,cpath(m,r),str(r),b]+S,G); X=(o+e).splitlines()
        v['refused']=[(x[1].replace('repo/'+m+'/',''),x[2]) for x in (re.match(r'REFUSED (.*?\.java): (.*)',l) for l in X) if x]; v['gpother']=[l[:200] for l in X if l.strip() and not re.match('COMPILED |REFUSED ',l)][:20]
        M,dif=cmp(b,'gp'); v['gp']=dict(t,rc=rc,compiled=sum(l.startswith('COMPILED ') for l in X),classes=len(M),differ=len(dif),dif=dif[:3000])
    for x in('rd','gp'): shutil.rmtree(OUT+'/'+x,ignore_errors=True)
    return v
if __name__=='__main__':
    a=sys.argv[1:]; os.makedirs(OUT,exist_ok=True)
    if a[0]=='ref':
        for r in (a[2] if len(a)>2 else '17').split(','):
            for m in open(a[1]).read().split(): ref(m,int(r))
    else:
        exe,out,lst=os.path.abspath(a[1]),a[2],a[3]; rels=(a[4] if len(a)>4 else '17').split(','); gp=os.path.abspath(a[5]) if len(a)>5 else None
        done={(d['m'],d['rel']) for d in map(json.loads,open(out))} if os.path.exists(out) else set()
        for r in map(int,rels):
            for m in open(lst).read().split():
                if (m,r) in done: continue
                more(); v=rd(exe,out,m,r,gp); open(out,'a').write(json.dumps(v)+'\n')
                print(m,r,v.get('skip') or f"{v['files']}f javac {v['javac']['cpu']}cpu {v['javac']['rss']}M | rd {v['tier'] or 'NONE'} rc={v['rc']} {v['rd']['cpu']}cpu {v['rd']['rss']}M differ={v['differ']}/{v['classes']} absent={v['absent']} refused={len(v['refused'])}",flush=True)
