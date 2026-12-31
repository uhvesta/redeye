"""adds test source sets to plan.json as MODULE#test"""
import sys,os,json
sys.path.insert(0,'$REDEYE_WORK/gcj/bin')
from mvn import *
sys.setrecursionlimit(5000); load_repo(); plan=json.load(open(G+'/plan.json')); plan={k:v for k,v in plan.items() if '#' not in k}
byga={}
for m,p in plan.items():
    if 'ga' in p: byga.setdefault(p['ga'],[]).append(m)
def one(m):
    q=plan[m]; t=next((x for x in('src/test/java','javatests') if os.path.isdir(f'{REPO}/{m}/{x}')),None)
    if not t or 'error' in q: return None
    e=eff(bypath[os.path.realpath(f'{REPO}/{m}/pom.xml')]); cp,miss=classpath(e,('compile','provided','system','runtime','test')); L=['@'+m]; need=[]
    for d in cp:
        ga=f"{d['g']}:{d['a']}:{d['v']}"
        if d['a']=='grpc-gcp' and d['v'].endswith('SNAPSHOT'): d['v']='1.24.0'; ga=''
        if ga in byga:
            c=sorted(byga[ga],key=lambda x:len(os.path.commonprefix([x,m])))[-1]
            if d['cl'] in('testlib','tests') or d['type']=='test-jar': L.append('@'+c+'#test'); need.append(c)
            elif not d['cl']: L.append('@'+c)
        elif d['type'] in('jar','bundle','test-jar') and not d['v'].endswith('SNAPSHOT'):
            try: L.append(fetch(d['g'],d['a'],d['v'],'jar',d['cl'] or('tests' if d['type']=='test-jar' else '')))
            except Missing: miss.append(('jar',ga))
    plan[m+'#test']=dict(ga='',src=t,cp=list(dict.fromkeys(L)),miss=miss,rel=q['rel'],relhow='test',files=sum(f.endswith('.java') for _,_,fs in os.walk(f'{REPO}/{m}/{t}') for f in fs),pp=q['pp'])
    return need
todo=[l for l in open(sys.argv[1]).read().split()]; seen=set()
while todo:
    m=todo.pop()
    if m in seen: continue
    seen.add(m); r=one(m); print(m,plan.get(m+'#test',{}).get('files'),plan.get(m+'#test',{}).get('miss'),stats,flush=True); todo+=r or []
json.dump(plan,open(G+'/plan.json.t','w'),indent=1); os.rename(G+'/plan.json.t',G+'/plan.json')
