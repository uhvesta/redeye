"""jd.py REFCLASS NEWCLASS [N]: first differences of javap -v without pool numbers"""
import subprocess,sys,re,difflib,os
J='$HOME/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home/bin/javap'
def t(p):
    s=subprocess.run([J,'-v','-p',p],capture_output=True,text=True).stdout.split('\n')
    return [re.sub(r'\s+',' ',re.sub(r'#\d+(, *\d+)?','#',l)) for l in s if not re.match(r'\s*#\d+ = |Classfile|\s*(Last modified|SHA-256|MD5)|\s*(constant pool|Constant pool)',l)]
if __name__=='__main__':
    a,b=t(sys.argv[1]),t(sys.argv[2]); N=int(sys.argv[3]) if len(sys.argv)>3 else 14
    d=[l for l in difflib.unified_diff(a,b,lineterm='',n=2) if l[:3] not in('---','+++')]
    print(len(d),'diff lines' if d else 'only pool order/bytes'); [print('  ',l[:150]) for l in d[:N]]
