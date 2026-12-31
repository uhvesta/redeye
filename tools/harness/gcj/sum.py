import json,sys,collections
G='$REDEYE_WORK/gcj'; tag=sys.argv[2] if len(sys.argv)>2 else '17'
L=[d for d in map(json.loads,open(sys.argv[1])) if str(d['rel'])==tag]; R=[d for d in L if not d.get('skip')]; S=[d for d in L if d.get('skip')]
kind=lambda m:(lambda b:'proto' if b.startswith('proto') else 'grpc' if b.startswith('grpc') else 'client/hand')(m.split('/')[-1])
def row(n,X):
    if not X: return
    t=collections.Counter('native' if d['tier']=='Hottest' else 'partly' if d['tier'].startswith('Hottest+') else 'javac' for d in X); k=[0 if d['tier']=='Hottest' else int(d['tier'].rsplit('=',1)[1]) if d['tier'].startswith('Hottest+') else d['files'] for d in X]
    nat=[d for d in X if d['tier']=='Hottest']; same=sum(not d['differ'] and not d['absent'] and d['rc']==0 for d in X)
    print(f"{n:12} modules {len(X)} (native {t['native']}, partly {t['partly']}, javac {t['javac']}); identical modules {same}; files {sum(d['files'] for d in X)}, to javac {sum(k)}; classes {sum(d['classes'] for d in X)}, differing {sum(d['differ'] for d in X)}, absent {sum(d['absent'] for d in X)}; rc!=0 {sum(d['rc']!=0 for d in X)}; MB {sum(d['bytes'] for d in X)/1e6:.1f}")
    print(f"{'':12} all-native modules: CPU javac {sum(d['javac']['cpu'] for d in nat):.0f}s redeye {sum(d['rd']['cpu'] for d in nat):.0f}s; memory median javac {sorted(d['javac']['rss'] for d in nat)[len(nat)//2] if nat else 0}M redeye {sorted(d['rd']['rss'] for d in nat)[len(nat)//2] if nat else 0}M, max {max([d['javac']['rss'] for d in nat] or [0])}/{max([d['rd']['rss'] for d in nat] or [0])}M")
row('all',R); [row(k,[d for d in R if kind(d['m'])==k]) for k in('proto','grpc','client/hand')]
for lo,hi in((0,1),(1,5),(5,20),(20,999)): row(f'{lo}-{hi} MB',[d for d in R if lo<=d['bytes']/1e6<hi])
print('left out',len(S),collections.Counter('javac fails' if d['skip'].startswith('javac') else d['skip'] for d in S)); [print('   ',d['m'],d['skip'][:220]) for d in S]
