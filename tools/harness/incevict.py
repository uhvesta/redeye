#!/usr/bin/env python3
"""incevict.py EXE ROUNDS: several targets by turns on one worker with a small limit, with edits; each against a cold compile."""
import sys,os,re,random
sys.path.insert(0,'$REDEYE_WORK'); exe=os.path.realpath(sys.argv[1]); N=int(sys.argv[2]); sys.argv=[sys.argv[0],'0']
src=open(sys.path[0]+'/incbench.py').read().split('\nN=')[0].split('\nif __name__')[0]
import importlib.util; import incbench as b
NAMES=os.environ.get('T','util,vfs,nestedset,events').split(',')
R=random.Random(5); base=b.W; os.makedirs(base,exist_ok=True); ts=[b.bazel_target(n,base) for n in (sys.argv[1:] and NAMES)]
W=b.Worker(exe); bad=0; again=0; n=0
for i in range(N):
    for t in R.sample(ts,len(ts)):
        p,x,m=b.spot(t); t.write(p,x[:m.end()]+f'    int zz{i} = {i};\n'+x[m.end():]) if i%2 else None
        r=W.run(t,f'{base}/{t.name}.jar')[2]; b.cold(exe,t,base+'/c.jar'); d=b.classes(f'{base}/{t.name}.jar')!=b.classes(base+'/c.jar'); bad+=d; n+=1
        c=int(re.search(r'compiled=(\d+)',r.output)[1]); again+=c>1
print(f'{n} builds, {bad} differ, {again} compiled more than one file again; worker {W.rss()} MB'); W.close()
