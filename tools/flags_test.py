"""Compares the command line of redeye with that of javac: exit code, standard output, standard error, written files.

usage: flags_test.py REDEYE JAVA_HOME... [-k WORD] [--every N] [-v] [-j N] [--work DIR]

Every case runs in a fresh directory with the same few files, once with each program. What javac does is kept in the work
directory, by JDK and case. A case counts as native when redeye's trace names no other compiler.
"""
import argparse, base64, concurrent.futures as cf, hashlib, json, os, re, shlex, shutil, subprocess, sys, tempfile, zipfile

A = 'public class A { int x = 1; static String f(int i) { return "a" + i; } }\n'
FILES = {
    'A.java': A,
    'B.java': 'public class B { A a; int g(java.util.List<String> l) { return l.size() + a.x; } }\n',
    'Bad.java': 'class Bad { int x = "s"; }\n',
    'sub/P.java': 'package p.q; public class P { interface I { void m(); } I i = () -> System.out.println(this); }\n',
    'use/U.java': 'class U { x.X v; }\n',
    'use/V.java': 'class V { x.X v; y.Y w; }\n',
    'with space/W.java': 'class W { }\n',
    'Dep.java': 'class Dep { java.util.Date d = new java.util.Date(1, 2, 3); java.util.List r = new java.util.ArrayList(); void f() { r.add(""); } }\n',
    'notjava.txt': 'text\n',
    'x.java/keep': '',
    'pk/none/package-info.java': 'package pk.none;\n',
    'pk/doc/package-info.java': '/** Doc; package no; */\n// package x;\npackage pk . doc ;\n',
    'pk/dep/package-info.java': '@Deprecated package pk.dep;\n',
    'pk/src/package-info.java': '@S package pk.src;\n@java.lang.annotation.Retention(java.lang.annotation.RetentionPolicy.SOURCE) @interface S {}\n',
    'pk/cls/package-info.java': '@C package pk.cls;\n@interface C {}\n',
    'lat.java': 'class lat { String s = "caf\xe9"; }\n'.encode('latin-1'),
    'win.java': 'class win { String s = "\x80\x93"; char c = \'\x99\'; }\n'.encode('latin-1'),
    'hole.java': 'class hole { String s = "\x81"; }\n'.encode('latin-1'),
    'utf.java': 'class utf { String s = "caf\u00e9 \u20ac \U0001f600"; int \u00fc; }\n'.encode(),
    'bom.java': '\ufeffclass bom { }\n'.encode(),
    'u16.java': 'class u16 { String s = "\u20ac\U0001f600"; }\n'.encode('utf-16'),
    'u16be.java': 'class u16be { String s = "\u20ac"; }\n'.encode('utf-16-be'),
    'u16le.java': 'class u16le { String s = "\u20ac"; }\n'.encode('utf-16-le'),
}
CASES = []
def case(args, files=None, env=None, since=17, until=99):
    CASES.append((args if isinstance(args, list) else shlex.split(args), files or {}, env or {}, since, until))

PAIRS = {'-cp': 'lib/x.jar', '-classpath': 'lib/x.jar', '--class-path': 'lib/x.jar', '-d': 'out', '-s': 'gen', '-h': 'hdr', '-encoding': 'UTF-8',
    '-sourcepath': '.', '--source-path': '.', '-Xmaxerrs': '5', '-Xmaxwarns': '5', '-Xstdout': 'log', '--release': '17', '-source': '17', '--source': '17',
    '-target': '17', '--target': '17', '-p': 'lib', '--module-path': 'lib', '-processorpath': 'lib/x.jar', '--processor-path': 'lib/x.jar',
    '--processor-module-path': 'lib', '-processor': 'no.Such', '--module-source-path': 'src', '--module-version': '1', '-m': 'zz', '--module': 'zz',
    '--system': 'none', '--upgrade-module-path': 'lib', '--add-modules': 'java.sql', '--limit-modules': 'java.base', '--add-exports': 'java.base/sun.security.util=ALL-UNNAMED',
    '--add-reads': 'java.base=java.sql', '--patch-module': 'java.base=lib', '--default-module-for-created-files': 'zz', '-profile': 'compact1',
    '-bootclasspath': 'lib/x.jar', '--boot-class-path': 'lib/x.jar', '-extdirs': 'lib', '-endorseddirs': 'lib', '-Djava.ext.dirs': 'x'}
FLAGS = ['-g', '-g:none', '-g:lines', '-g:vars', '-g:source', '-g:lines,vars,source', '-g:source,lines', '-g:lines,,vars', '-g:lines,', '-nowarn', '-verbose', '-deprecation',
    '-parameters', '-Werror', '-Xlint', '-Xlint:all', '-Xlint:none', '-Xlint:-options', '-Xlint:deprecation,-unchecked', '-Xdoclint', '-Xdoclint:none', '-Xdoclint:all/protected',
    '-Xdoclint/package:p.*', '-Xprint', '-XprintRounds', '-XprintProcessorInfo', '-Xprefer:source', '-Xprefer:newer', '-Xpkginfo:always', '-Xpkginfo:legacy', '-Xpkginfo:nonempty',
    '-implicit:none', '-implicit:class', '-proc:none', '-proc:only', '-proc:full', '-Akey', '-Akey=value', '-Aa.b=c', '-Aa.b.c', '-XDfoo', '-XDfoo=bar', '-XD', '-XDrawDiagnostics',
    '-Xdiags:compact', '-Xdiags:verbose', '--enable-preview', '-J-Xmx300m', '-J-Dfoo=bar', '--disable-line-doc-comments', '-Xplugin:NoSuch', '-Xbootclasspath:lib/x.jar',
    '-Xbootclasspath/p:lib/x.jar', '-Xbootclasspath/a:lib/x.jar', '-Djava.ext.dirs=lib', '-Djava.endorsed.dirs=lib', '-XDcompilePolicy=simple', '-XDcompilePolicy=byTodo',
    '-XDshould-stop.ifError=FLOW', '-XDshouldStopPolicyIfError=FLOW', '-XDaddTypeAnnotationsToSymbol=true', '-XDignore.symbol.file', '-XDuseUnsharedTable=true', '-XDstringConcat=inline', '-XDstringConcat=indy']
SHOWS = ['--help', '-help', '-?', '--help-extra', '-X', '--help-lint', '--version', '-version', '--full-version', '-fullversion']
WRONG = ['', '-', '--', '@', '-foo', '--foo', '--foo=bar', '-proc:foo', '-proc', '-proc:', '-g:foo', '-g:', '-g:none,lines', '-g:LINES', '-implicit', '-implicit:foo', '-Xpkginfo', '-Xpkginfo:foo',
    '-Xprefer:foo', '-Xprefer', '-Xdiags', '-Xdiags:foo', '-Xlint:foo', '-Xlint:', '-Xlint:all,foo', '-Xdoclint:foo', '-Xdoclint:', '--version=3', '--help=x', '-Werror=1', '-parameters:x', '-Xplugin', '-Xplugin:',
    '-Xbootclasspath', '-release', '--encoding', '-A', '-A=x', '-A1', '-Aa..b', '-Aa-b=c', '-d=x', '-cp=x', '--releas', '-Xfoo', '-Q', '-J', '-J-Xfoo', '--class-path=', '--release=', '--source=', '--target=', '--module-path=', '--add-modules=',
    '-VERSION', '-G', '-nowarn:x', '-verbose=1', '-XDfoo=', '-Akey=', '-Akey==', '-Aclass', '-Aa.class=1', '-Akey=a b', '--enable-preview=1', '-deprecation:x']

for f in FLAGS:
    case([f, 'A.java']); case(['A.java', f]); case([f, f, '-d', 'out', 'A.java', 'sub/P.java']); case([f])
for o, v in PAIRS.items():
    case([o, v, 'A.java']); case(['A.java', o, v]); case([o]); case(['A.java', o]); case([o, '', 'A.java']); case([o, v])
    case([f'{o}={v}', 'A.java'])
    case([o, 'nowhere', o, v, 'A.java']); case([o, v, o, 'nowhere', 'A.java']); case([o, v, 'use/U.java', '-d', 'out'])
for s in SHOWS:
    case([s]); case([s, 'A.java']); case(['A.java', s]); case([s, 'missing.java']); case([s, '-foo']); case(['-foo', s]); case([s, s]); case(['-Xstdout', 'log', s]); case([s, '-Xstdout', 'log'])
case('--help --version A.java'); case('-version --help-lint Bad.java'); case('-Xstdout log -version A.java'); case('-version -Xstdout log Bad.java'); case('-Xstdout a.log --version -Xstdout b.log -version')
for w in WRONG:
    case([w]); case([w, 'A.java']); case(['A.java', w]); case(['-d', 'out', w, 'A.java', '-bar'])

# Sources.
for a in ['A.java', 'B.java', 'A.java B.java', 'A.java A.java', 'A.java ./A.java', 'missing.java', 'A.java missing.java', 'missing.java A.java', 'missing.java -foo', '-foo missing.java', 'x.java', 'A.java x.java',
          'notjava.txt', 'A', 'Foo', 'Foo Bar', 'Foo A.java', 'A.java Foo -d nowhere/x', 'A.class', 'sub', 'java.lang.String', 'a/b', '1x', 'Foo -encoding foo', '-proc:only Foo', '-processor no.Such Foo', 'A.JAVA', '.java', 'dir/',
          'Bad.java', 'Bad.java A.java', '-d out Bad.java', 'Dep.java', '-d out Dep.java', '-Xlint Dep.java', '-nowarn Dep.java', '-Xlint:all -Werror Dep.java', '-d out sub/P.java', 'sub/P.java',
          '-Xstdout log Bad.java', '-Xstdout log Dep.java', '-Xstdout log A.java', '-Xstdout nod/log A.java', '-Xstdout out A.java', '-Xstdout log -foo', '-Xstdout log', '-Xstdout log missing.java', '-Xstdout a -Xstdout b Bad.java', "-Xstdout '' A.java"]:
    case(a, {'out/keep': ''} if '-Xstdout out' in a else None)
case(['with space/W.java']); case(['-d', 'with space/o', 'with space/W.java'])

# The output directory.
for a in ['-d out A.java', '-d a/b/c A.java', '-d nowhere Bad.java', '-d A.java B.java', '-d A.java Foo', '-d notjava.txt A.java --enable-preview', '-d A.java', '-d A.java -encoding foo B.java', '-d notjava.txt/x A.java', '-d out/ A.java', '-d ./out A.java',
          '-d a -d b A.java', '-d a A.java -d b', "-d '' A.java", '-d . A.java', '-h A.java B.java', '-s notjava.txt A.java', '-s nowhere A.java', '-h nowhere A.java', '-s a -s b A.java', '-d link A.java']:
    case(a)

# Class paths.
for a in ['use/U.java', '-cp lib/x.jar use/U.java', '-cp nothere.jar:lib/x.jar use/U.java', '-cp lib/x.jar:nothere use/U.java', '-cp lib/x.jar -cp lib/y.jar use/U.java', '-cp lib/y.jar -cp lib/x.jar use/U.java', '-cp lib use/U.java',
          "-cp 'lib/*' use/U.java use/V.java", "-classpath 'lib/*' use/V.java", "--class-path 'lib/*' use/V.java", "'--class-path=lib/*' use/V.java", "-cp 'none/*' use/U.java", "-cp 'lib/x*' use/U.java", "-cp '*' use/U.java", "-cp ':lib/x.jar' use/U.java B.java",
          "-cp 'lib/x.jar:' use/U.java B.java", '-cp : B.java', "-cp '' B.java", '-cp lib B.java', '-cp nothere A.java', "-cp ' lib/x.jar' use/U.java", '-cp notjava.txt A.java', '-cp notjava.txt use/U.java', '-cp lib/bad.jar A.java', '-cp lib/bad.jar use/U.java', '-cp lib/x.jar:lib/x.jar use/U.java',
          "-Xlint:path -cp nothere A.java", '-cp cls use/U.java', "-processorpath 'lib/*' A.java"]:
    case('-d out ' + a)
for v in ['lib/x.jar', 'lib/*', '', ':', 'nothere', 'none/*', 'lib/x.jar:']:
    case('-d out use/U.java', env={'CLASSPATH': v}); case('-d out B.java', env={'CLASSPATH': v}); case('-d out -cp lib/y.jar use/U.java', env={'CLASSPATH': v})
case(['-d', 'out', '-cp', '--release', 'A.java']); case(['-cp']); case(['A.java', '-cp', '-d', 'out'])

# Releases.
for v in ['8', '9', '10', '11', '16', '17', '18', '19', '20', '21', '22', '23', '24', '25', '26', '99', '7', '6', '5', '1.8', '1.7', '08', '1', '0', '-1', 'x', '1.9', '9.0', '17.0', ' 17', '+17', '1.17']:
    case(['-d', 'out', '--release', v, 'A.java']); case(['--release', v]); case([f'--release={v}', 'A.java'])
    case(['-d', 'out', '-source', v, 'A.java']); case(['-d', 'out', '-target', v, 'A.java']); case(['-d', 'out', '-source', v, '-target', v, 'A.java'])
    case(['--release', v, '--enable-preview', '-d', 'out', 'A.java']); case(['--source', v, '--enable-preview', '-d', 'out', 'A.java']); case(['-profile', 'compact1', '--release', v, 'A.java']); case(['-profile', 'zzz', '-target', v, 'A.java'])
for a in ['--release 17 --release 11 -d out A.java', '--release 11 --release 99 A.java', '--release 99 -foo', '-foo --release 99', '--release 17 -source 17 A.java', '--release 17 -target 17 A.java', '-target 17 -source 17 --release 17', '-target 17 --release 17 missing.java',
          '-source 17 -target 11 A.java', '-source 11 -target 17 -d out A.java', '--release 17 --system none A.java', '--release 17 -bootclasspath lib/x.jar A.java', '--enable-preview -d out A.java', '--enable-preview', '--enable-preview Foo', '--enable-preview -encoding foo A.java',
          '--enable-preview -profile compact1 A.java', '-profile compact1 -encoding foo A.java', '-profile compact1 Foo', '--release 17 -encoding foo A.java', '--release 8 -encoding foo A.java', '-Xlint -encoding foo A.java', '-Werror -encoding foo A.java']:
    case(a)

for a in ['-nowarn', '-Xlint:none', '-Xlint:-options', '-Xlint:-path', '-Xlint', '-Werror']: case(f'{a} -d out -source 17 -target 17 A.java'); case(f'{a} -d out --release 8 A.java')
for a in ['missing.java --version', '--version x.java', '--version A.java missing.java', '--version missing.java -foo', '--version missing.java --help-lint', '--version -Xstdout log missing.java', '--version --release 99 A.java', '--version --release 99', '--version -d A.java B.java', '--version -d A.java', '--version Foo',
          '--version -encoding foo A.java', '--version --enable-preview A.java', '--version -source 17 --release 17 A.java', '--version --release 17 -source 17', '--release 99 -source 17 A.java', '-source 17 --release 99', '--release 99 -target 99 A.java', '--release 99 A.java -d A.java', '--release 99 Foo', '--release 99 missing.java', '--release 99 -profile compact1 A.java',
          '--release 99 --enable-preview A.java', '-proc:none -processorpath x', '-processorpath x -proc:none', '-proc:full -proc:none', '-proc:none -proc:full', '-processor x', '-proc:none -processor x', '-Akey -s x', "--processor-path ''", 'missing.java x.java', '-Xprint --version', '--version -help -version --help', '-Xstdout log --help -Xstdout log2 --help A.java', '--version -Xstdout log --version A.java']:
    case(a)

# Argument files.
def arg(text, line='@af', **k): case(line, {'af': text}, **k)
for t in ['-d out A.java', '-d\nout\nA.java\n', '-d out # comment A.java\nB.java', '# all\n-d out A.java', '-d "out" \'A.java\'', '-d "a b" A.java', "-d 'a b' A.java", '-d "a\\tb" A.java', '-d a\\b A.java', '-d "a\\\\b" A.java', '-d "a\\\n   b" A.java', '-d out A.java#x', '-d out A.java #x', '#', '',
          ' \t\r\n\f', '-d\tout\fA.java\r\n', '-d "out', '-d "out A.java\nB.java', '""', '-d out "" A.java', '@af2', '-J-Xmx300m A.java', '-foo', '-cp lib/* use/U.java', '-cp "lib/x.jar" -d out use/U.java', '--class-path= -d out A.java', '-d o"u"t A.java', "-d 'o\"u' A.java", '-d "o\'u" A.java',
          '-d out A.java\x0bB.java', '-d "a\\qb" A.java', '-version', '--release', '-Akey="a b" -d out A.java', '-d out \\\nA.java', '-d "out\\', '-d out\r\nA.java\rB.java', "-d ou\\'t A.java", '-d "" A.java']:
    arg(t); arg(t, 'B.java @af'); arg(t, '@af B.java -d last')
case('@nofile'); case('A.java @nofile'); case('-foo @nofile'); case('@nofile -foo'); case('@sub'); case('@A.java'); case('@@af', {'af': 'A.java', '@af': 'A.java'}); case('-cp @af A.java', {'af': 'lib/x.jar'}); case('-version @nofile'); case('@af @af2', {'af': '-d out', 'af2': 'A.java'})
case('@af', {'af': b'-d \xff A.java'}); case('@af', {'af': '-d \u00fcb A.java'}); case(['@with space/af'], {'with space/af': '-d out A.java'}); case('-J-Xmx300m @af', {'af': 'A.java'})

# The environment.
for v in ['', ' ', '-d out', '-d "o u"', "-d 'o u'", '-foo', '@af', '@nofile', '"', "-d 'x", '-J-Xmx300m', '-version', '# x', '-d o\\u', '-d "a\\tb"', '-cp lib/*', 'B.java', '-d "o"\'u\'', '--release 17', '-Xlint']:
    case('A.java', {'af': '-d out'}, {'JDK_JAVAC_OPTIONS': v}); case('', {'af': '-d out'}, {'JDK_JAVAC_OPTIONS': v}); case('-d last use/U.java', {'af': '-d out'}, {'JDK_JAVAC_OPTIONS': v})
for n in ['JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS']:
    for v in ['', '-Dfoo=bar', '-Xmx300m', '-Xfoo', '-Dfoo="a b"']:
        for a in ['-d out A.java', 'Bad.java', '-version', '-foo', '']: case(a, env={n: v})
case('-d out A.java', env={'JAVA_TOOL_OPTIONS': '-Dx=1', '_JAVA_OPTIONS': '-Dy=1'})
case('-d out A.java', env={'LANG': 'de_DE.UTF-8', 'LC_ALL': 'de_DE.UTF-8'}); case('-foo', env={'LANG': 'ja_JP.UTF-8', 'LC_ALL': 'ja_JP.UTF-8'}); case('--help', env={'LC_ALL': 'C'})
for j in ['-J-Xmx300m', '-J-Dfile.encoding=ISO-8859-1', '-J-Duser.language=de', '-J', '-J-Xfoo', '-J-version', '-J--add-opens=jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED', '-J--add-exports=jdk.compiler/com.sun.tools.javac.zzz=ALL-UNNAMED', '-J-ea', '-J-XX:+UseSerialGC', '-J@af', '-J-Xss4m']:
    for a in [[], ['-d', 'out', 'A.java'], ['-foo'], ['-version']]: case([j] + a); case(a + [j])
case('-d -J-Xmx300m out A.java')

# Character sets.
for f in ['lat', 'win', 'hole', 'utf', 'bom', 'u16', 'u16be', 'u16le', 'A']:
    for e in [None, 'UTF-8', 'utf8', 'ISO-8859-1', 'latin1', 'ISO8859_1', 'US-ASCII', 'ASCII', 'windows-1252', 'Cp1252', 'UTF-16', 'UTF-16BE', 'UTF-16LE', 'x-UTF-16LE-BOM', 'UTF-32', 'ISO-8859-15', 'macroman', 'KOI8-R', 'IBM037', 'Shift_JIS', 'GBK', 'nonesuch', 'x y', '']:
        case(['-d', 'out'] + (['-encoding', e] if e is not None else []) + [f + '.java'])
case('-encoding UTF-8 -encoding ISO-8859-1 -d out lat.java'); case('-encoding foo -encoding ISO-8859-1 -d out lat.java'); case('-encoding ISO-8859-1 -encoding foo -d out lat.java'); case('-encoding foo'); case('-encoding foo Foo'); case('-encoding foo missing.java')

# package-info classes.
for m in ['', '-Xpkginfo:always', '-Xpkginfo:legacy', '-Xpkginfo:nonempty', '-Xpkginfo:always -Xpkginfo:legacy', '-Xpkginfo:always -g:none', '-Xpkginfo:always -g', '-Xpkginfo:always -g:lines', '-Xpkginfo:always --release 17']:
    for p in ['none', 'doc', 'dep', 'src', 'cls']: case(f'{m} -d out pk/{p}/package-info.java')
    case(f'{m} -d out pk/none/package-info.java pk/doc/package-info.java pk/dep/package-info.java pk/src/package-info.java pk/cls/package-info.java A.java')

# Limits, and options together.
MANY = 'class Many { ' + ' '.join(f'int v{i} = "";' for i in range(130)) + ' }\n'
WARN = '@SuppressWarnings("deprecation") class Warn { ' + ' '.join(f'java.util.List r{i} = new java.util.ArrayList();' for i in range(130)) + ' }\n'
for n in ['0', '1', '3', '-1', 'x', '', '99', '200', '2147483648', ' 3', '+3']:
    case(['-Xmaxerrs', n, 'Many.java'], {'Many.java': MANY}); case(['-Xlint:rawtypes', '-Xmaxwarns', n, 'Warn.java'], {'Warn.java': WARN}); case(['-Xmaxerrs', n, '-Xmaxwarns', n, '-d', 'out', 'A.java'])
case('-Xmaxerrs 1 -Xmaxerrs 3 Many.java', {'Many.java': MANY})
for a in ['-proc:none -proc:only A.java', '-proc:only -proc:none -d out A.java', '-g:none -g -d out A.java', '-g -g:none -d out A.java', '-g:lines -g:vars -d out A.java', '-g:lines -g -d out A.java', '-g:lines -g:none -d out A.java', '-g:none -g:lines -d out A.java', '-g:source,lines -g:vars -d out A.java', '-implicit:none -implicit:class -d out B.java', '-implicit:none -d out B.java', '-Akey -Akey=1 -Aother -d out A.java',
          '-processor no.Such -proc:none -d out A.java', "-processor '' -d out A.java", '-processorpath lib/x.jar -d out A.java', '-processorpath nothere -d out A.java', "-processorpath '' -d out A.java", '-proc:full -d out A.java', '-proc:only -d out A.java', '-proc:only -Xlint:none -d out A.java', '-XprintRounds -d out A.java',
          '-cp lib/mf.jar -d out use/U.java', '-cp lib/svc.jar -d out use/U.java', '-cp lib/svc.jar -proc:none -d out use/U.java', '-processorpath lib/svc.jar -d out A.java', '-cp svcdir -d out A.java', '-Xprefer:source -implicit:none -d out A.java B.java',
          '-Xdiags:verbose -d out Bad.java', '-Xdiags:compact -d out Bad.java', '-XDrawDiagnostics -d out Bad.java', '-verbose -version', '-Xprint', '-Xprint java.lang.Runnable', '-Xprint A.java', '-d out -nowarn -g:source,lines -encoding utf-8 -XDfoo --release 17 -proc:none -Xmaxerrs 9 A.java B.java sub/P.java']:
    case(a)

ENV_DROPPED = ['CLASSPATH', 'JDK_JAVAC_OPTIONS', 'JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS', 'JDK_JAVA_OPTIONS']

def version_of(home):
    with open(home + '/release', errors='replace') as f:
        m = re.search(r'^JAVA_VERSION="([^"]+)"', f.read(), re.M)
    if not m: return None
    parts = re.findall(r'\d+', m.group(1))
    if not parts: return None
    return int(parts[1]) if parts[0] == '1' and len(parts) > 1 else int(parts[0])

def make_jars(work, home):
    d = work + '/jars'
    if os.path.isdir(d): return d
    t = d + '.part'; shutil.rmtree(t, ignore_errors=True); os.makedirs(t + '/c')
    for n in 'xy':
        os.makedirs(f'{t}/c/{n}'); open(f'{t}/c/{n}/{n.upper()}.java', 'w').write(f'package {n}; public class {n.upper()} {{ }}\n')
        subprocess.run([home + '/bin/javac', '--release', '17', f'{n}/{n.upper()}.java'], cwd=t + '/c', check=True)
    def jar(name, *entries):
        with zipfile.ZipFile(f'{t}/{name}', 'w', zipfile.ZIP_DEFLATED) as z:
            for n, data in entries: z.writestr(zipfile.ZipInfo(n, (2020, 1, 1, 0, 0, 0)), data)
    X = ('x/X.class', open(t + '/c/x/X.class', 'rb').read()); Y = ('y/Y.class', open(t + '/c/y/Y.class', 'rb').read())
    jar('x.jar', X); jar('y.jar', Y)
    jar('mf.jar', ('META-INF/MANIFEST.MF', 'Manifest-Version: 1.0\nClass-Path: x.jar\n\n'))
    jar('svc.jar', X, ('META-INF/services/javax.annotation.processing.Processor', 'no.Such\n'))
    os.rename(t, d)
    return d

def fill(d, jars, extra):
    for name, text in {**FILES, **extra}.items():
        p = os.path.join(d, name); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f: f.write(text if isinstance(text, bytes) else text.encode())
    os.makedirs(d + '/lib'); os.makedirs(d + '/cls/x'); os.makedirs(d + '/svcdir/META-INF/services'); os.makedirs(d + '/real'); os.symlink('real', d + '/link')
    for n in ['x.jar', 'y.jar']: shutil.copy(f'{jars}/{n}', d + '/lib')
    for n in ['mf.jar', 'svc.jar']: shutil.copy(f'{jars}/{n}', d + '/lib')
    shutil.copy(jars + '/c/x/X.class', d + '/cls/x')
    open(d + '/lib/bad.jar', 'w').write('no jar\n'); open(d + '/svcdir/META-INF/services/javax.annotation.processing.Processor', 'w').write('no.Such\n')

def written(d):
    out = {}
    for root, dirs, files in os.walk(d):
        for n in dirs: out[os.path.relpath(os.path.join(root, n), d) + '/'] = ''
        for n in files: out[os.path.relpath(os.path.join(root, n), d)] = hashlib.sha1(open(os.path.join(root, n), 'rb').read()).hexdigest()
    return out

def run(program, c, home, jars, extra_env):
    args, files, env, _, _ = c
    d = tempfile.mkdtemp(prefix='flags-')
    try:
        fill(d, jars, files); before = written(d)
        e = {k: v for k, v in os.environ.items() if k not in ENV_DROPPED}; e.update(env); e.update(extra_env); e['JAVA_HOME'] = home
        p = subprocess.run([program] + args, cwd=d, env=e, stdin=subprocess.DEVNULL, capture_output=True, timeout=300)
        after = written(d)
        clean = lambda b: b.decode('utf-8', 'backslashreplace').replace(os.path.realpath(d), '<DIR>').replace(d, '<DIR>')
        return [p.returncode, clean(p.stdout), clean(p.stderr), {k: v for k, v in after.items() if before.get(k) != v}]
    finally: shutil.rmtree(d, ignore_errors=True)

def settle(text): return re.sub(r'\[(total|wrote|loading|parsing (started|completed)|checking|search path)[^\n]*', '[...]', re.sub(r'\d+ ?ms', 'N ms', text))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('redeye'); ap.add_argument('homes', nargs='+'); ap.add_argument('-k', default=''); ap.add_argument('--every', type=int, default=1); ap.add_argument('-v', action='store_true'); ap.add_argument('-j', type=int, default=2); ap.add_argument('--work', default='flags-work')
    o = ap.parse_args(); exe = os.path.abspath(o.redeye); work = os.path.abspath(o.work); os.makedirs(work, exist_ok=True)
    jars = make_jars(work, o.homes[0]); failed = 0
    for home in o.homes:
        v = version_of(home); store = f'{work}/javac{v}.json'; known = json.load(open(store)) if os.path.exists(store) else {}
        todo = [c for c in CASES if c[3] <= v <= c[4] and o.k in ' '.join(c[0]) + str(c[2])][::o.every]
        def key(c): return hashlib.sha1(repr((c[:3], FILES)).encode()).hexdigest()
        def one(c):
            want = known.get(key(c)) or run(home + '/bin/javac', c, home, jars, {})
            got = run(exe, c, home, jars, {'REDEYE_TRACE': '1'})
            trace = [l for l in got[2].split('\n') if l.startswith('[redeye] ')]
            got[2] = '\n'.join(l for l in got[2].split('\n') if not l.startswith('[redeye] '))
            how = 'part' if any('+Normal' in l for l in trace) else 'javac' if any('tier=' in l and 'Hottest' not in l for l in trace) else 'native'
            return c, want, got, how
        n = {'native': 0, 'part': 0, 'javac': 0}; bad = 0; slow = []
        with cf.ThreadPoolExecutor(o.j) as ex:
            for c, want, got, how in ex.map(one, todo):
                known[key(c)] = want; n[how] += 1
                if how != 'native': slow.append((want[0], c))
                w = [want[0], settle(want[1]), settle(want[2]), want[3]]; g = [got[0], settle(got[1]), settle(got[2]), got[3]]
                if w != g:
                    bad += 1; print(f'{v} DIFF {how} {c[0]} {c[2]} files={[k for k in c[1]]}')
                    for i, name in enumerate(['exit', 'out', 'err', 'files']):
                        if w[i] != g[i]: print(f'   {name}: javac {str(w[i])[:300]!r}\n   {" " * len(name)}  redeye {str(g[i])[:300]!r}')
                    sys.stdout.flush()
        json.dump(known, open(store, 'w'))
        if o.v:
            for rc, c in slow: print(f'{v} by javac, exit {rc}: {c[0]} {c[2]} {list(c[1])}')
        print(f'JDK {v}: {len(todo)} cases, {bad} differ; native {n["native"]}, partly {n["part"]}, javac {n["javac"]}', flush=True); failed += bad
    sys.exit(1 if failed else 0)

if __name__ == '__main__': main()
