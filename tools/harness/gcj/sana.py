"""sana.py SAMPLE: self time, callers of memmove, inclusive time per function (excludes waits)."""
import sys,re,collections
rows=[]
for l in open(sys.argv[1],errors='replace'):
    if 'Sort by top' in l or 'Total number in stack' in l: break
    m=re.match(r'^([\s+!:|]*)(\d+) (.+?)  \(in ',l)
    if m: rows.append((len(m[1]),int(m[2]),re.sub(r'\$[0-9a-f]{20,}.*','',m[3]).replace('blood$','').replace('langserve_langserve.','ls.')))
    elif re.match(r'^([\s+!:|]*)(\d+) (Thread|\?\?\?)',l):
        m=re.match(r'^([\s+!:|]*)(\d+) (.*)',l); rows.append((len(m[1]),int(m[2]),m[3][:20]))
inc=collections.Counter(); slf=collections.Counter(); mm=collections.Counter(); st=[]; tot=0
kids=[0]*len(rows); 
stack=[]
for i,(d,n,f) in enumerate(rows):
    while stack and rows[stack[-1]][0]>=d: stack.pop()
    if stack: kids[stack[-1]]+=n
    stack.append(i)
WAIT={'__ulock_wait2','__psynch_cvwait','kevent','__semwait_signal','semaphore_wait_trap','__wait4','__ulock_wait','mach_msg2_trap'}
stack=[]
for i,(d,n,f) in enumerate(rows):
    while stack and rows[stack[-1]][0]>=d: stack.pop()
    stack.append(i); s=n-kids[i]
    if s<=0 or f in WAIT: continue
    tot+=s; slf[f]+=s; fr=[rows[j][2] for j in stack]
    for x in set(fr): inc[x]+=s
    if 'memmove' in f or f=='_platform_memset' or 'malloc' in f or 'free' in f or f=='_tlv_get_addr':
        c=[x for x in fr if not re.search(r'mem(move|set)|malloc|free|tlv|buf_|rt\.|szone|tiny|small|^std\.|__blood|realloc|DYLD|stub',x)]; mm[(f if 'mem' in f else 'alloc/tlv')+' < '+' < '.join(reversed(c[-3:]))]+=s
print('busy samples',tot)
k=int(sys.argv[2]) if len(sys.argv)>2 else 25
print('SELF'); [print(f'  {100*n/tot:5.1f}% {f}') for f,n in slf.most_common(k)]
print('CALLERS'); [print(f'  {100*n/tot:5.1f}% {f[:230]}') for f,n in mm.most_common(k)]
print('INCL'); [print(f'  {100*n/tot:5.1f}% {f}') for f,n in inc.most_common(k*3)]
