#!/usr/bin/env python3 -I
"""incfuzz.py EXE TARGET EDITS [SEED]: random edits of the sources of a target, one or more at a time. After each the warm worker's jar and
verdict are held against a cold compile of the same text. Prints how many files each took and the first difference."""
import sys,os,re,random,time,collections; sys.path.insert(0,'$REDEYE_WORK'); import incbench as b
exe=os.path.realpath(sys.argv[1]); name=sys.argv[2]; b.ENV['REDEYE_JAVAC']=os.environ.get('FUZZ_JAVAC','off'); N=int(sys.argv[3]); seed=int(sys.argv[4]) if len(sys.argv)>4 else 1; R=random.Random(seed)
os.makedirs(b.W); t=b.bazel_target(name,b.W); W=b.Worker(exe); orig={p:open(p,encoding='utf-8',newline='').read() for p in t.src}; cur=dict(orig)
ID=re.compile(r'[A-Za-z_$][\w$]*'); METH=re.compile(r'\n( +)((?:public |private |protected |static |final |abstract |synchronized |default )*)((?:<[^>\n]*> )?)([\w.]+(?:<[^\n(){}]*>)?(?:\[\])*) (\w+)\(([^()\n]*)\)([^;{}()\n]*)([{;])')
FIELD=re.compile(r'\n( +)((?:public |private |protected |static |final )+)([\w.<>\[\], ?]+?) (\w+)( = [^;\n{}]*)?;'); CLS=re.compile(r'\n *((?:public |private |protected |static |final |abstract |sealed )*)(class|interface|enum|record) (\w+)([^{\n]*)\{')
names=collections.Counter(x for s in orig.values() for x in set(ID.findall(s))); shared=[x for x,c in names.items() if 2<=c]
types=[m[3] for s in orig.values() for m in CLS.finditer(s)]
def pick(rx,s): ms=list(rx.finditer(s)); return R.choice(ms) if ms else None
def sub(s,m,x): return s[:m.start()]+x+s[m.end():]
k=[0]
def edit(s):
    k[0]+=1; n=k[0]; kind=R.choice(['body','body','body','literal','drop','line','lines','addm','addm','addpriv','overload','overload','rename','ret','param','vis','static','fin','const','addf','nested','ext','import','importstar','type','throws','default','enumc','swap','anno']+['va','va','va','ctorva','ctorva','wide','wide','const','unfinal','fieldwide']*2)
    m=pick(METH,s)
    if kind=='body' and m and m[8]=='{': return kind,s[:m.end()]+f' int zz{n} = {n}; if (zz{n} > 3) zz{n}++; '+s[m.end():]
    if kind=='literal':
        x=pick(re.compile(r'(?<=[ (,])\d{1,3}(?=[;,)])'),s); return (kind,sub(s,x,str(R.randrange(200)))) if x else None
    if kind=='drop':
        x=pick(re.compile(r'\n +(?!return|throw|\})[\w.]+\([^{}\n]*\);(?=\n)'),s); return (kind,sub(s,x,'')) if x else None
    if kind=='line': return kind,s.replace('\n','\n\n',1)
    if kind=='lines' and m: return kind,s[:m.start()]+'\n// x'+s[m.start():]
    if kind in('addm','addpriv') and m:
        nm=R.choice(shared) if R.random()<.7 else f'zz{n}'; ty=R.choice(['int','String','Object',R.choice(types)]); v='0' if ty=='int' else 'null'
        return kind,s[:m.start()]+f"\n    {'private static ' if kind=='addpriv' else R.choice(['public static ','static ','public default ' if 'interface ' in s else 'public ','final '])}{ty} {nm}({R.choice(['','int a','Object a','String a, int b'])}) {{ return {v}; }}"+s[m.start():]
    if kind=='overload' and m and m[6]:
        ps=re.sub(r'\b(int|long|String|Object|List|[A-Z]\w+)\b(?=[ <])',lambda x:R.choice(['int','long','Object','String',x[0]]),m[6]); g=m[3]
        return kind,s[:m.start()]+f'\n{m[1]}{m[2].replace("abstract ","")}{g}{m[4]} {m[5]}({ps}) {{ throw new RuntimeException(); }}'+s[m.start():]
    if kind=='rename' and m: return kind,s[:m.start(5)]+R.choice([m[5]+'Q',R.choice(shared)])+s[m.end(5):]
    if kind=='ret' and m and m[4] not in('return','new','else'): return kind,s[:m.start(4)]+R.choice(['int','long','Object','String','void',R.choice(types)])+s[m.end(4):]
    if kind=='param' and m: return kind,s[:m.start(6)]+R.choice(['',m[6]+(', ' if m[6] else '')+f'int zz{n}','Object o','long a',m[6].replace('final ','')])+s[m.end(6):]
    if kind=='vis' and m: return kind,s[:m.start(2)]+R.choice(['','public ','private ','protected '])+re.sub('public |private |protected ','',m[2])+s[m.end(2):]
    if kind=='static' and m: return kind,s[:m.start(2)]+(m[2].replace('static ','') if 'static ' in m[2] else m[2]+'static ')+s[m.end(2):]
    # Edits that callers compile with, to other code.
    if kind=='va' and m and '...' not in m[6] and '@Override' not in s[max(0,m.start()-40):m.end(1)]: return kind,s[:m.start(6)]+m[6]+(', ' if m[6].strip() else '')+f'int... zz{n}'+s[m.end(6):]
    if kind=='ctorva':
        x=pick(re.compile(r'\n +(?:public |private |protected )?([A-Z]\w+)\(([^()]*)\)(?: throws [\w, ]+)? \{\n'),s)
        return (kind,s[:x.start(2)]+x[2]+(', ' if x[2].strip() else '')+f'int... zz{n}'+s[x.end(2):]) if x and '...' not in x[2] else None
    if kind=='wide' and m:
        q=re.sub(r'\bint (?=\w)','long ',m[6]); q=q if q!=m[6] else re.sub(r'\b(String|Path|List<[^<>]*>|Collection<[^<>]*>) (?=\w)','Object ',m[6]); return kind,s[:m.start(6)]+q+s[m.end(6):]
    if kind in('unfinal','fieldwide'):
        x=pick(re.compile(r'static final (int|long|String|boolean) \w+ = '),s)
        return (kind,sub(s,x,x[0].replace('final ','') if kind=='unfinal' else x[0].replace('int','long').replace('String','Object'))) if x else None
    f=pick(FIELD,s)
    if kind=='fin' and f: return kind,s[:f.start(2)]+(f[2].replace('final ','') if 'final ' in f[2] else f[2]+'final ')+s[f.end(2):]
    if kind=='const':
        x=pick(re.compile(r'(static final (?:int|long|boolean|String) \w+ = )([^;\n]+);'),s)
        return (kind,sub(s,x,x[1]+R.choice([x[2]+(' + 1' if 'int' in x[1] or 'long' in x[1] else ' + "x"' if 'String' in x[1] else ' | true'),'"k"' if 'String' in x[1] else 'true' if 'boolean' in x[1] else '77'])+';')) if x else None
    if kind=='addf' and f: return kind,s[:f.start()]+f"\n    {R.choice(['public static final int','static final String','private int','Object'])} {R.choice(shared+['zz%d'%n])}{R.choice([' = null','',' = 5'])};"+s[f.start():]
    c=pick(CLS,s)
    if kind=='nested' and c: return kind,s[:c.end()]+f"\n  {R.choice(['static class','private static class','interface','enum'])} {R.choice(types+shared+['Zz%d'%n])} {{ }}\n"+s[c.end():]
    if kind=='ext' and c and c[2]!='enum': return kind,s[:c.start(4)]+R.choice(['',c[4].split(' implements ')[0]+' ',f' extends {R.choice(types)} ',(c[4].rstrip()+' implements java.io.Serializable ') if 'implements' not in c[4] and c[2]!='interface' else c[4]])+s[c.end(4):]
    if kind=='type' and c: return kind,s[:c.start(1)]+R.choice(['final ','abstract ','','public ','static '])+c[1]+s[c.end(1):]
    i=pick(re.compile(r'\nimport ([\w.]+);'),s)
    if kind=='import' and i: return kind,sub(s,i,R.choice(['',i[0]+'\nimport java.util.List;','\nimport java.awt.*;'+i[0]]))
    if kind=='importstar' and i: return kind,sub(s,i,'\nimport '+i[1].rsplit('.',1)[0]+'.*;')
    if kind=='throws' and m: return kind,s[:m.start(7)]+R.choice([' ',' throws Exception ',' throws java.io.IOException '])+s[m.end(7):]
    if kind=='default':
        x=pick(re.compile(r'\n( +)([\w<>\[\], ]+ \w+\([^()\n]*\));'),s); return (kind,sub(s,x,f'\n{x[1]}default {x[2]} {{ throw new RuntimeException(); }}')) if x and 'interface ' in s and 'return' not in x[0] else None
    if kind=='enumc':
        x=re.search(r'enum \w+[^{\n]*\{',s); return (kind,s[:x.end()]+f'\n  ZZ{n},'+s[x.end():]) if x else None
    if kind=='swap' and m:
        ms=[x for x in METH.finditer(s) if x[8]==';']; 
        if len(ms)>1: a,z=ms[0],ms[-1]; return kind,s[:a.start()]+z[0]+s[a.end():z.start()]+a[0]+s[z.end():]
    if kind=='anno' and m: return kind,s[:m.end(1)]+R.choice(['@Deprecated ','@SafeVarargs ','@SuppressWarnings("x") '])+s[m.end(1):]
def verdict(r):
    if hasattr(r,'exit_code'): m=re.search(r'reason=(.*)',r.output); return 0 if r.exit_code==0 else m[1] if m else r.output[:200]
    m=re.search(r'-> Normal: (.*)',r.stderr); return 0 if r.returncode==0 else m[1] if m else r.stderr[-200:]
was=None; wtxt={}; stat=collections.Counter(); kinds=collections.Counter(); share=[]; W.run(t,b.W+'/w.jar'); t0=time.time()
def tier(x): m=re.search(r'tier=(\S+)',x); return m[1] if m else '?'
for i in range(N):
    k0=[]
    for _ in range(R.choice([1,1,1,2,3])):
        p=R.choice(t.src); e=edit(cur[p])
        if e and e[1]!=cur[p]: k0.append((e[0],os.path.basename(p))); cur[p]=e[1]; t.write(p,e[1])
    if not k0: continue
    for f in ('w','c'):
        if os.path.exists(f'{b.W}/{f}.jar'): os.remove(f'{b.W}/{f}.jar')
    r=W.run(t,b.W+'/w.jar',digests=R.random()<.9)[2]; c=b.cold(exe,t,b.W+'/c.jar')[2]; ok=verdict(c)==0; stat['ok' if ok else 'error']+=1; kinds.update(x for x,_ in k0)
    m=re.search(r'compiled=(\d+)',r.output); share.append((ok,int(m[1]) if m else -1))
    vr,vc=[re.sub(r'/\S*/(?=\w+\.java)','',str(v)) for v in(verdict(r),verdict(c))]
    # The worker does not look further than text that does not parse.
    if vr.endswith(': syntax') and vc!='0': stat['syntax']+=1
    elif vr!=vc: print('VERDICT',i,k0,'warm:',vr[:200],'| cold:',vc[:200],m and m[0]); stat['verdict']+=1
    elif ok:
        x,y=b.classes(b.W+'/w.jar'),b.classes(b.W+'/c.jar'); d=[n for n in set(x)|set(y) if x.get(n)!=y.get(n)]
        now={n:y[n] for n in y}
        if was is not None:
            ed={os.path.basename(q)[:-5] for q in t.src if cur[q]!=wtxt[q]}
            if any(now.get(n)!=was.get(n) for n in set(now)|set(was) if os.path.basename(n)[:-6].split('$')[0] not in ed): stat['reached others']+=1
        was,wtxt=now,dict(cur)
        if d: print('DIFF',i,k0,d[:5],r.output[:200]); stat['diff']+=1
    else:
        ef=re.search(r'(\w+)\.java:\d',vc); stat['error elsewhere']+=bool(ef and ef[1]+'.java' not in [x for _,x in k0])
        # Errors stay with some of the edits, the rest is taken back, so that most builds pass.
        if W.run(t,b.W+'/w.jar')[2].exit_code==0: print('LOST ERROR',i,k0); stat['lost']+=1
        if R.random()<.9:
            for p in t.src:
                if cur[p]!=orig[p]: cur[p]=orig[p]; t.write(p,orig[p])
    if len([p for p in t.src if cur[p]!=orig[p]])>12:
        p=R.choice([p for p in t.src if cur[p]!=orig[p]]); cur[p]=orig[p]; t.write(p,orig[p])
print(name,'seed',seed,dict(stat),f'{time.time()-t0:.0f} s, worker {W.rss()} MB; kinds',dict(kinds)); v=[n for ok,n in share if ok and n>=0]
if v: v.sort(); print('files compiled in builds that passed: median',v[len(v)//2],'mean',sum(v)/len(v),'of',len(t.src))
W.close(); b.shutil.rmtree(b.W); sys.exit(any(stat[x] for x in('diff','verdict','lost')))
