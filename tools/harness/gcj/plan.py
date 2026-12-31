import sys,os,json,collections,time
sys.path.insert(0,'$REDEYE_WORK/gcj/bin')
from mvn import *
sys.setrecursionlimit(5000); load_repo(); mods=[l.strip()[2:] for l in open(G+'/mods.txt')]
plan={}; byga={}
ALT={}
for q in bypath.values():
    sd=T(q.root,'build/sourceDirectory')
    if sd and q.path:
        r=os.path.relpath(os.path.dirname(q.path),os.path.realpath(REPO)); dd=os.path.join(os.path.dirname(q.path),sd)
        if os.path.isdir(dd): ALT[r]=sd; mods.append(r) if r not in mods else None
for m in mods:
    p=os.path.realpath(f'{REPO}/{m}/pom.xml')
    if p in bypath:
        e=eff(bypath[p]); byga.setdefault((e.g,e.a,e.v),[]).append(m)
print('dups',{k:v for k,v in byga.items() if len(v)>1})
for i,m in enumerate(mods):
    p=os.path.realpath(f'{REPO}/{m}/pom.xml')
    if p not in bypath: plan[m]=dict(error='no pom'); continue
    try:
        e=eff(bypath[p]); cp,miss=classpath(e); L=[]
        for d in cp:
            if d['a']=='grpc-gcp' and d['v'].endswith('SNAPSHOT'): d['v']='1.24.0'  # its own sources need protoc
            k=(d['g'],d['a'],d['v'])
            if k in byga and not d['cl'] and d['type']=='jar':
                c=byga[k]; c=sorted(c,key=lambda x:len(os.path.commonprefix([x,m])))[-1]; L.append('@'+c)
            elif k in local:
                if d['type']=='jar' and not d['cl'] and local[k][0].pk=='jar': print('NOSRC',m,k)   # module without main sources
                elif d['type']!='pom': miss.append(('localkind',)+key(d))
            elif d['type'] in('jar','bundle','test-jar'):
                try: L.append(fetch(d['g'],d['a'],d['v'],'jar',d['cl'] or('tests' if d['type']=='test-jar' else '')))
                except Missing: miss.append(('jar',)+k)
        pp=[]
        for g,a,v in procpaths(e):
            f=Eff(); f.deps={(g,a,'jar',''):dict(g=g,a=a,v=v,scope='compile',type='jar',cl='',opt=False,ex=[])}; f.man={}
            for d in classpath(f)[0]:
                try: pp.append('@'+byga[(d['g'],d['a'],d['v'])][0] if (d['g'],d['a'],d['v']) in byga else fetch(d['g'],d['a'],d['v'],'jar'))
                except Missing: miss.append(('procjar',d['a']))
        r,how=release(e); n=sum(f.endswith('.java') for _,_,fs in os.walk(f'{REPO}/{m}/{ALT.get(m,"src/main/java")}') for f in fs)
        plan[m]=dict(src=ALT.get(m,'src/main/java'),ga=f'{e.g}:{e.a}:{e.v}',cp=L,miss=miss,rel=r,relhow=how,files=n,pp=pp)
    except Exception as x: plan[m]=dict(error=repr(x))
    if i%100==0: print(i,stats,flush=True)
json.dump(plan,open(G+'/plan.json','w'),indent=1)
print(stats,len(plan),'errors',[(m,p['error']) for m,p in plan.items() if 'error' in p][:20])
print(collections.Counter(p.get('rel') for p in plan.values()),collections.Counter(p.get('relhow') for p in plan.values()))
mi=collections.Counter(str(x) for p in plan.values() for x in p.get('miss',[])); print(len([1 for p in plan.values() if p.get('miss')]),mi.most_common(30))
