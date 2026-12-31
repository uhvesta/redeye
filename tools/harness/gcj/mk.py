"""mk.py MODULE NAME: prof/NAME.cp and prof/NAME.files"""
import json,sys,os
G='$REDEYE_WORK/gcj'; m,n=sys.argv[1:3]; p=json.load(open(G+'/plan.json'))[m]
open(f'{G}/prof/{n}.cp','w').write(':'.join(G+'/modjars/'+x[1:].replace('/','__')+'.jar' if x[0]=='@' else x for x in p['cp']))
L=sorted(os.path.join(a,f) for a,_,fs in os.walk(f"{G}/repo/{m}/{p['src']}") for f in fs if f.endswith('.java'))+sorted(os.path.join(a,f) for a,_,fs in os.walk(f"{G}/gen/{m.replace('/','__')}") for f in fs if f.endswith('.java'))
open(f'{G}/prof/{n}.files','w').write('\n'.join(L)); print(len(L),[x for x in p['cp'] if x[0]=='@' and not os.path.exists(G+'/modjars/'+x[1:].replace('/','__')+'.jar')])
