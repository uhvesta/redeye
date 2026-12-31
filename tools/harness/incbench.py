#!/usr/bin/env python3 -I
"""incbench.py ROUNDS TARGETS EXE...: targets of Bazel (util, vfs, nestedset, ..) or repositories of the corpus, each with every EXE in turn:
cold, warm unchanged, one body edit, one signature edit. Medians in ms, CPU seconds of the worker beside."""
import json,os,sys,subprocess,time,shutil,statistics,zipfile,hashlib,re,importlib.util
S='$REDEYE_WORK'; W=S+'/incwork/%d'%os.getpid()
ROOT='$REDEYE_WORK/other'
J24=os.path.expanduser('~/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home'); ENV=dict(os.environ,JAVA_HOME=J24)
sp=importlib.util.spec_from_file_location('w',S+'/inc/tools/test_bazel_worker.py'); w=importlib.util.module_from_spec(sp); sys.modules['w']=w; sp.loader.exec_module(w)
_d={}
def digest(p,cache):
    q=os.path.join(ROOT,p)
    if cache and q in _d: return _d[q]
    r=hashlib.sha256(open(q,'rb').read()).digest() if os.path.isfile(q) else b''
    if cache: _d[q]=r
    return r
class Target:
    def __init__(s,name,src,cp,rel,base):
        s.name,s.cp,s.rel=name,cp,rel; s.src=[]; s.dir=f'{base}/src/{name}'
        for p in src:
            q=os.path.realpath(os.path.join(ROOT,p)); d=s.dir+q; os.makedirs(os.path.dirname(d),exist_ok=True); shutil.copyfile(q,d); s.src.append(d)
        s.dig={p:digest(p,False) for p in s.src}
    def write(s,p,text): open(p,'w',encoding='utf-8',newline='').write(text); s.dig[p]=hashlib.sha256(text.encode()).digest()
    def args(s,out): return ['--release',str(s.rel),'-proc:none','-nowarn','-cp',':'.join(s.cp),'--output',out,'--verbose','--target_label=//x:'+s.name,*s.src]
    def inputs(s): return [w.WorkerInput(p,s.dig[p]) for p in s.src]+[w.WorkerInput(p,digest(p,True)) for p in s.cp]
def bazel_target(name,base):
    for a in json.load(open(S+'/bz/aq.json'))['actions']:
        v=[x for f in a.get('paramFiles',[]) for x in f['arguments']] if '--sources' not in a['arguments'] else a['arguments']
        def grab(k):
            if k not in v: return []
            i=v.index(k)+1; o=[]
            while i<len(v) and not v[i].startswith('--'): o.append(v[i]); i+=1
            return o
        l=grab('--target_label')
        if l and l[0].rsplit(':')[-1]==name: return Target(name,[x for x in grab('--sources') if x.endswith('.java')],grab('--classpath'),21,base)
    o=f'{S}/corpus/out/{name}'; return Target(name,open(o+'/files').read().split(),open(S+'/cp727').read().strip().split(':'),json.load(open(o+'/ref.json'))['rel'],base)
class Worker:
    def __init__(s,exe): s.p=subprocess.Popen([exe,'--persistent_worker'],cwd=ROOT,env=ENV,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=open(W+'-stderr.txt','a'))
    def cpu(s):
        t=subprocess.run(['ps','-o','time=','-p',str(s.p.pid)],capture_output=True,text=True).stdout.strip(); m,x=t.rsplit(':',1); h=0
        if ':' in m: h,m=m.split(':')
        return int(h)*3600+int(m)*60+float(x)
    def rss(s): return int(subprocess.run(['ps','-o','rss=','-p',str(s.p.pid)],capture_output=True,text=True).stdout)//1024
    def run(s,t,out,digests=True):
        q=w.write_delimited(w.encode_work_request(w.WorkRequest(arguments=t.args(out),inputs=t.inputs() if digests else [])))
        c=s.cpu(); a=time.time(); s.p.stdin.write(q); s.p.stdin.flush(); r=w.decode_work_response(w.read_delimited_stream(s.p.stdout)); return time.time()-a,s.cpu()-c,r
    def close(s): s.p.stdin.close(); s.p.wait()
def classes(p):
    z=zipfile.ZipFile(p); return {n:z.read(n) for n in z.namelist() if n.endswith('.class')}
def cold(exe,t,out,tag='c'):
    f=f'{out}.args'; open(f,'w').write('\n'.join(t.args(out))+'\n'); a=time.time(); u=os.times(); r=subprocess.run([exe,'@'+f],cwd=ROOT,env=ENV,capture_output=True,text=True); v=os.times(); return time.time()-a,v[2]+v[3]-u[2]-u[3],r
# The first method with a body in a plain class: where to put a statement, and where a method.
M=re.compile(r'\n( {2,4})(?:public|private|protected|static|final| )+[\w<>\[\]., ?]+ \w+\([^()]*\)[^;{}=]*\{\n')
def spot(t):
    n=[]
    for p in t.src:
        x=open(p,encoding='utf-8').read(); m=M.search(x)
        if m and re.search(r'\n(public )?(final |abstract )*class ',x): n.append((p,x,m))
    return n[len(n)//2]
if __name__=='__main__':
    N=int(sys.argv[1]); names=sys.argv[2].split(','); exes=[os.path.realpath(e) for e in sys.argv[3:]]; os.makedirs(W)
    for name in names:
        t=bazel_target(name,W); p,x,m=spot(t); A={}; note={}
        def add(k,e,r): A.setdefault((k,e),[]).append(r[:2]); note[k,e]=(getattr(r[2],'output',None) or getattr(r[2],'stderr','') ).strip().split('\n')[0][:110]
        for r in range(min(N,3)):
            for e in exes: add('cold',e,cold(e,t,f'{W}/{name}.jar'))
        ws={e:Worker(e) for e in exes}
        for e in exes: add('worker first',e,ws[e].run(t,f'{W}/{name}.jar'))
        for r in range(N):
            t.write(p,x)
            for e in exes: ws[e].run(t,f'{W}/{name}.jar')
            for e in exes: add('unchanged',e,ws[e].run(t,f'{W}/{name}.jar'))
            t.write(p,x[:m.end()]+f'{m[1]*2}int zz{r} = {r}; if (zz{r} > 5) zz{r}++;\n'+x[m.end():])
            for e in exes: add('body edit',e,ws[e].run(t,f'{W}/{name}.jar'))
            h=re.search(r'\n(public )?(final |abstract )*class [^{]*\{',x).end(); t.write(p,x[:h]+f'\n{m[1]}static int zz{r}(int a) {{ return a + {r}; }}'+x[h:])
            for e in exes: add('signature edit',e,ws[e].run(t,f'{W}/{name}.jar'))
        print(f'{name}: {len(t.src)} files, {len(t.cp)} jars; edits in {os.path.basename(p)}')
        for (k,e),v in A.items(): print(f'  {k:15} {os.path.relpath(e,S):28} {statistics.median(a for a,_ in v)*1000:8.1f} ms {statistics.median(b for _,b in v):7.2f} s cpu  {note[k,e]}',flush=True)
        for e in exes: print('  memory',os.path.relpath(e,S),ws[e].rss(),'MB'); ws[e].close()
    shutil.rmtree(W)
