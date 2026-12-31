"""refs.py OUT.jsonl [TAG] [N]: refusal reasons, grouped; differing classes"""
import json,sys,collections,re
G='$REDEYE_WORK/gcj/'
tag=sys.argv[2] if len(sys.argv)>2 else '17'; n=int(sys.argv[3]) if len(sys.argv)>3 else 6
g=collections.defaultdict(list); df=[]
for l in open(sys.argv[1]):
    d=json.loads(l); v=d if 'runs' not in d and str(d['rel'])==tag else d.get('runs',{}).get(tag)
    if not v: continue
    for f,w in v.get('refused',[]): g[re.sub(r' @\d+$','',w)].append((d['m'],f,re.search(r'@(\d+)',w)))
    for k in v.get('dif',[]): df.append((d['m'],k))
    if 'gp' in v:
        for k in ([] if 'runs' not in d else v['gp']['dif']): df.append(('gp:'+d['m'],k))
        for o in filter(str.strip,v['gp'].get('other',v.get('gpother',[]))): print('OTHER',d['m'],o.replace(G,'')[:260])
for w,L in sorted(g.items(),key=lambda x:-len(x[1])):
    print(len(L),w[:170])
    for m,f,o in L[::max(1,len(L)//n)][:n]:
        if o: b=open(f'{G}repo/{m}/{f}' if not f.startswith('gen') else G+f,'rb').read(); o=int(o[1]); s=re.sub(r'\s+',' ',b[max(0,o-60):o].decode('utf8','replace'))+'<<>>'+re.sub(r'\s+',' ',b[o:o+110].decode('utf8','replace')); print('    ',f.split('/')[-1]+':'+str(b[:o].count(b'\n')+1),s)
        else: print('    ',f)
print(len(df),'differing'); [print('  ',*x) for x in df[:n*5]]
