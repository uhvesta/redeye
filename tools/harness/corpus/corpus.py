#!/usr/bin/env python3
"""corpus.py ref|run [-j N] [--only a,b] [--exe GP] [--tag T]: many repos, javac against the new backend.

ref: the largest set of a repo's main sources that javac compiles without its build tool: files with errors are dropped
     until none is left. Sources of all modules go in together, with the newest of every jar in the local caches.
run: the same files through the driver, then verification and comparison, and a table."""
import argparse, collections, concurrent.futures as cf, glob, json, os, re, shutil, subprocess, sys, time
S = '$REDEYE_WORK'
J = os.path.expanduser('~/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home')
OUT = S + '/corpus/out'
SKIP = re.compile(r'/(test|tests|androidTest|testFixtures|jmh|it|integration-test|integrationTest|test-[a-z-]+|testData|testdata|test_data|resources|examples?|samples?|java-templates|archetype-resources|build|target)/')

def repos():
    d = {}
    for base in ('/tmp/oss-50', '/tmp/oss-langs/java'):
        for p in sorted(glob.glob(base + '/*')):
            if os.path.isdir(p): d.setdefault(os.path.basename(p), p)
    d.setdefault('guava', '/tmp/oss-corpus/guava/guava')
    return d

def jars():
    best = {}
    for root in ('~/.m2/repository', '~/.gradle/caches/modules-2/files-2.1'):
        for p in glob.glob(os.path.expanduser(root) + '/**/*.jar', recursive=True):
            b = os.path.basename(p)
            if re.search(r'(sources|javadoc|tests|-android)\.jar$', b): continue
            m = re.match(r'(.+?)-(\d[\w.+-]*)\.jar$', b)
            k, v = (m.group(1), m.group(2)) if m else (b, '0')
            key = [int(x) if x.isdigit() else -1 for x in re.split(r'[.\-+_]', v)]
            if k not in best or key > best[k][0]: best[k] = (key, p)
    return ':'.join(sorted(p for _, p in best.values()))

def sources(p):
    out = []
    for d, ds, fs in os.walk(p):
        ds[:] = [x for x in ds if not x.startswith('.')]
        for f in fs:
            if f.endswith('.java') and f not in ('module-info.java', 'package-info.java'):
                q = os.path.join(d, f)
                if not SKIP.search(q[len(p):]) and ' ' not in q: out.append(q)
    return sorted(out)

ERR = re.compile(r'^(/[^:]+\.java):(\d+): error: (.*)$', re.M)
def ref(name, path, cp, rel):
    o = f'{OUT}/{name}'
    if os.path.exists(o + '/ref.json'): return json.load(open(o + '/ref.json'))
    shutil.rmtree(o, ignore_errors=True); os.makedirs(o)
    fs = sources(path); total = len(fs); why = ''; rounds = 0; t0 = time.time()
    while fs and rounds < 60 and time.time() - t0 < 900:
        rounds += 1
        open(o + '/files', 'w').write('\n'.join(fs) + '\n')
        shutil.rmtree(o + '/ref', ignore_errors=True)
        try:
            r = subprocess.run([J + '/bin/javac', '-J-Xmx3g', '-nowarn', '-proc:none', '-implicit:none', '-encoding', 'UTF-8', '-Xmaxerrs', '100000', '--release', str(rel), '-cp', cp, '-sourcepath', '/var/empty', '-d', o + '/ref', '@' + o + '/files'], capture_output=True, timeout=600)
        except subprocess.TimeoutExpired: why = 'javac timeout'; fs = []; break
        t = (r.stdout + r.stderr).decode('utf-8', 'replace')
        if r.returncode == 0: break
        bad = {m.group(1) for m in ERR.finditer(t)}
        open(o + '/javac.log', 'w').write(t[:200000])
        keep = [f for f in fs if f not in bad]
        if len(keep) == len(fs): why = 'javac: ' + t.strip().splitlines()[-1][:100] if t.strip() else 'javac failed'; fs = []; break
        fs = keep
    else:
        if fs: why = 'did not settle'; fs = []
    n = sum(len([x for x in f if x.endswith('.class')]) for _, _, f in os.walk(o + '/ref')) if fs else 0
    res = dict(repo=name, total=total, files=len(fs), classes=n, why=why, rounds=rounds, rel=rel)
    json.dump(res, open(o + '/ref.json', 'w')); return res

def run(name, cp, exe, tag):
    o = f'{OUT}/{name}'; i = json.load(open(o + '/ref.json'))
    if not i['files']: return dict(i, state='no reference')
    fs = open(o + '/files').read().split(); new = f'{o}/{tag}'
    shutil.rmtree(new, ignore_errors=True); t = time.time(); rc = 0
    with open(f'{o}/{tag}.log', 'wb') as lg:
        try: rc = subprocess.run([exe, J, cp, str(i['rel']), new] + fs, stdout=lg, stderr=subprocess.STDOUT, timeout=900).returncode
        except subprocess.TimeoutExpired: rc = 'timeout'
        except OSError as e: rc = str(e)[:40]
    took = time.time() - t
    log = open(f'{o}/{tag}.log', errors='replace').read()
    c = lambda k: len(re.findall('^' + k, log, re.M))
    why = collections.Counter(re.sub(r'\d+', 'N', re.sub(r"'[^']*'", 'X', m)) for m in re.findall(r'^REFUSED .*?\.java: (.*?)(?: @\d+)?$', log, re.M))
    errs = collections.Counter(re.sub(r"'[^']*'", 'X', m)[:90] for m in re.findall(r'^ERROR .*?\.java:\d+: (.*)$', log, re.M))
    v = ''
    if os.path.isdir(new):
        try: v = subprocess.run([J + '/bin/java', '-Xmx4g', '-cp', S + '/tool', 'VerifyAll', o + '/ref', new, cp], capture_output=True, text=True, timeout=900).stdout
        except subprocess.TimeoutExpired: v = 'verify timeout'
    open(f'{o}/{tag}.verify', 'w').write(v)
    m = re.search(r'classes=(\d+) identical=(\d+) invalid=(\d+) not_in_javac=(\d+)', v)
    g = [int(x) for x in m.groups()] if m else [0, 0, 0, 0]
    r = dict(i, compiled=c('COMPILED'), refused=c('REFUSED'), errfiles=len(set(re.findall(r'^ERROR (.*?\.java):', log, re.M))), rc=rc, secs=round(took, 1), made=g[0], same=g[1], invalid=g[2], extra=g[3], why_refused=why.most_common(60), errors=errs.most_common(40))
    json.dump(r, open(f'{o}/{tag}.json', 'w')); return r

ap = argparse.ArgumentParser(); ap.add_argument('what'); ap.add_argument('-j', type=int, default=4); ap.add_argument('--only'); ap.add_argument('--exe', default=S + '/dev/build/gp'); ap.add_argument('--tag', default='new'); ap.add_argument('--rel', type=int, default=17); ap.add_argument('--max', type=int, default=10**9)
a = ap.parse_args(); os.makedirs(OUT, exist_ok=True)
rs = repos()
if a.only: rs = {k: v for k, v in rs.items() if k in a.only.split(',')}
cpf = S + '/corpus/cp'
if not os.path.exists(cpf): open(cpf, 'w').write(jars())
cp = open(cpf).read()
with cf.ThreadPoolExecutor(a.j) as ex:
    if a.what == 'ref':
        for f in cf.as_completed([ex.submit(ref, k, v, cp, a.rel) for k, v in rs.items()]):
            r = f.result()
            if r['total']: print(f"{r['repo']:32} {r['files']:5}/{r['total']:5} files {r['classes']:6} classes {r['rounds']:3} rounds {r['why']}", flush=True)
    else:
        todo = [k for k in rs if os.path.exists(f'{OUT}/{k}/ref.json') and 0 < json.load(open(f'{OUT}/{k}/ref.json'))['files'] <= a.max]
        exe = f'{OUT}/exe-{a.tag}'; shutil.copy(a.exe, exe); all_ = []
        for f in cf.as_completed([ex.submit(run, k, cp, exe, a.tag) for k in todo]):
            r = f.result(); all_.append(r)
            print(f"{r['repo']:30} files {r['compiled']:5}/{r['files']:5} refused {r['refused']:4} errfiles {r['errfiles']:4} classes {r['made']:5}/{r['classes']:5} same {r['same']:5} invalid {r['invalid']:3} extra {r['extra']:3} rc {r['rc']} {r['secs']}s", flush=True)
        t = lambda k: sum(r[k] for r in all_)
        print(f"TOTAL repos {len(all_)} all_files_compiled {sum(r['compiled'] == r['files'] for r in all_)} whole_repo_identical {sum(r['same'] == r['classes'] for r in all_)} files {t('compiled')}/{t('files')} classes {t('made')}/{t('classes')} same {t('same')} invalid {t('invalid')} extra {t('extra')} bad_rc {sum(r['rc'] != 0 for r in all_)}")
        for k in ('why_refused', 'errors'):
            c = collections.Counter(); 
            for r in all_:
                for w, n in r[k]: c[w] += n
            print('--', k); [print(f'{n:7} {w}') for w, n in c.most_common(45)]
