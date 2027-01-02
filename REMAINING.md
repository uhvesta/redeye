# Redeye: what is left, how we know it is right, how we work

State of 2027-01-02 (wrap-up after Track A.5 promotion to `main` at `1ea282e`; Wave 5+6+7 staging branches left unpushed locally pending remaining test fixes). `identical` means the class file is byte for byte that of javac 24.

## 1. Where the code is

| Where | What | State |
|---|---|---|
| redeye `main` (`1ea282e` + this update) | Track A.5 on top of §3A + Waves 1–3, pinned to `langserve` `b04f3015` | `check` ok, **1,058/1,058 unit tests** (`executed=416 cached=642` on 2nd run), builds, **oracle 30/30**, **parity 8–25 0/18,000** (7,312 fallbacks). Corpus Parts 1+2 (124/185 repos): 87/87 Hottest identical, 35 Normal, **2 `rc=1` false-rejects** (`commons-lang`, `commons-text`: varargs `null` in `langserve` `a1ce5c93`); Part 3 timed out |
| redeye `stage/re-w5w6-combined` (`ac6dc23`, local only) | Wave 5 + Wave 6 + Wave 7 combined (188 commits + check fixes) | `check` ok, **1,383/1,396 unit tests** (13 failing, incl. 2 `Index.sym` bounds-check traps); not built or pushed |
| redeye `stage/re-w6b` (`e210908`, local only) | 11 remaining `fix/re-*` tips off `52a35e6` | uncompiled/unrun; 8 conflicts against `stage/re-w5w6-combined` |
| langserve `work/java-merge` (`b04f3015`) | the typechecker `redeye` `main` is pinned to | Track A.5 gate passed (`check` ok, `java_frontend` 34/34, `pf_start_pr4` 8/8, `langserve.java` 1,536/1,536). Known regression found afterward by redeye corpus: `a1ce5c93` omitted `null` from `direct_arr` in `engine/sem/java_over.blood` (`commons-lang`, `commons-text`) |
| langserve `stage/ls-wave5` (`b328f18e`, local only) | Wave 5 staging (Blood 0.0.25) | `check` ok; `java_frontend` 33/39 (6 failures: `ModuleFile.read` calls `cls()` which now checks CP tag 7 instead of module/package tags 19/20); `langserve.java` not completed at wrap-up |
| redeye `wip/*`, `fix/*`, langserve `work/java-*`, `work/pf-*` | older or unmerged pieces | unmerged/unverified unless explicitly listed below |
| redeye `wip/harness` | older scripts, reports, failing cases | core corpus/parity/gcj scripts ported into `tools/` |

## 2. Measured on `work/merge` (promoted to `main`)

**185 open source repositories**, annotation processing off, each at its own release, JDK 24:

Previous machine (macOS arm64, 29,184 files):

| | Repositories | Identical |
|---|---:|---:|
| all native (Hottest) | 140 | 139 |
| native, javac for the files refused | 32 | 30 |
| all by javac (Normal) | 13 | not evidence about redeye |

26,948 of 29,184 files (92%) were compiled natively. One class file differs in each of termux-app, pkl and spotbugs.
12 of the 13 go to javac because of Lombok, mockito because of one method the checker is not certain of.

Initial Linux baseline (`fa1bb35ca` / `efa4e2071`, Linux x86-64, JDK 24.0.2, 1,518 Maven JARs, 34,874 files):

| | Repositories | Identical |
|---|---:|---:|
| all native (Hottest) | 126 | 122 |
| native, javac for the files refused | 40 | 32 |
| all by javac (Normal) | 18 | not evidence about redeye |
| crash (`rc=101`) | 1 (`vavr`) | 0 (433 classes missing) |

30,846 of 34,874 files (88.4%) compiled natively; 4,028 to javac; 18 native classes differed in 12 repos plus `vavr` crashing.

**Current 3A result (`e1bcc95` + `Gen.outside` `head_spot` + `Gen.poly_call` `poly_arg_key`, pinned to `langserve` `6bcdb06d`, Linux x86-64, JDK 24.0.2, 1,542 JARs, 34,935 files, 56,872 classes)**:

| | Repositories | Identical |
|---|---:|---:|
| all native (Hottest) | 124 | 124 |
| native, javac for the files refused | 43 | 43 |
| all by javac (Normal) | 18 | not evidence about redeye |
| crash | 0 | 0 |

**31,283 of 34,935 files (89.5%) compiled natively; 3,652 went to javac. 0 classes differ, 0 extra, 0 crashes.** (Run in 3 batches: 62 + 62 + 61 repos; 71.4s + 202.1s + 203.4s.)

**Google Dialogflow** (732 files): 2,320 classes identical, 9.4 s of CPU (macOS arm64; **not yet re-measured on Linux**). A
slightly earlier build took 8.6 s where a cold javac took 27.4 s and a warm one 9.9 s: about 3x less CPU than cold, only
a little less than warm.

**Suites run on this build (Linux x86-64)**:
- `blood check --all-errors`: `ok: check`.
- `blood test --timeout 30`: **228/228 pass** (`redeye.gen` + workspace; note: 2nd run reported `executed=93 cached=135`, not yet `executed=0`).
- `blood build redeye.main -o build/redeye`: `ok`.
- `tools/oracle.py` (JDK 24): **30/30 PASS** (`COMPILE_FAIL=0, VERIFY_ERROR=0, RUNTIME_DIFF=0, CRASH=0`).
- `tools/parity.py` (JDK 25 reference, 0 unverified), releases `8,11,17,21,24,25`, CLI: **0 mismatches in 1,956 results** (787 ok-accept, 1,169 fallbacks, 0 unverified; exact instructions 5,733/5,745, exact line numbers 5,733/5,745; soft differences 0/787).
- `tools/parity.py` (JDK 25 reference, 0 unverified), releases `8,11,17,21,24,25`, worker: **0 mismatches in 1,956 results** (787 ok-accept, 1,169 fallbacks, 0 unverified; exact instructions 5,733/5,745, exact line numbers 5,733/5,745; soft differences 0/787).
- `tools/parity.py --cross-check` (JDK 17/21/24/25), CLI: **0 mismatches in 1,304 results** (787 ok-accept, 517 fallbacks, 0 unverified).
- `tools/parity.py --strict --code -v` (JDK 17/21/24/25), CLI: **12 mismatches in 1,312 results** (`Ternaries`, `WideJumps`, `WideJumpsTry` across 17/21/24/25; exact instructions 5,973/5,985, exact line numbers 5,973/5,985; soft 0/795).
- **Validation Round 1 (`tools/corpus/val_round1.tsv`, 10 unseen repos)**:
  - **6/10 0 differ**: `eclipse-collections`, **`grpc-java` (464/464 Hottest, `differ=0 extra=0` after `encloses` forwarding-bridge fix)**, `reactor-core`, `streamex`, `thrift`, `tink-java`.
  - **`helidon`**: **40 -> 13 -> 1 differ** (1,307 native / 8 javac; only remaining differ is `io/helidon/common/GenericType.class`, where `create(instance.getClass())` hits a `langserve` overload-inference bug picking `create(Class<N>)` instead of `create(Type)`).
  - **`junit-framework`**, **`jetty`**, **`protobuf`**: root-caused in `langserve` (fixes prepared on `langserve` Val 1 / Wave 2B branches, pending gate & pin bump).
- **Not yet run on this build**: full `val_round1.tsv` re-run after `langserve` bump, `val_round2.tsv`, `tools/harness/incfuzz.py`, Dialogflow (`gcj/`) ref + `pq.sh` + CPU baseline, JUnit suites, Bazel/Maven/Gradle builds, annotation processing enabled, Windows/macOS.

**From earlier builds, to be repeated**: 635 Bazel targets with 0 of 1,866 classes different; 19 upstream JUnit suites,
72,363 tests, no difference from javac, with some files compiled by javac.

### Track A.5 (`1ea282e`, pinned to `langserve` `b04f3015`, Linux x86-64, JDK 24.0.2 / JDK 25 parity ref)

- `blood check --all-errors`: `ok: check`.
- `blood test --timeout 30`: **1,058/1,058 pass** (run 1: `executed=486 cached=572`; run 2: `executed=416 cached=642`).
- `blood build redeye.main -o build/redeye`: `ok` (14 MB, untracked).
- `tools/oracle.py --redeye ./build/redeye`: **30/30 PASS** (`COMPILE_FAIL=0, VERIFY_ERROR=0, RUNTIME_DIFF=0, CRASH=0`, 105.3s).
- `tools/parity.py --exe ./build/redeye` (JDK 25 ref, releases 8–25, CLI+worker): **0 mismatches in 18,000 results** (`4,425` ok-accept, `919` ok-reject, `3,656` fallback per mode; `0` crash, `0` false-accept, `0` false-reject, `0` bad-bytecode, `0` wrong-output, `0` unverified; exact instructions `64,070/64,134`, exact line numbers `64,124/64,134`, soft `34/8,850`; same first message `1,186/1,838`, same error lines `1,540/1,838`, 479.5s).
- **`val_round1.tsv` (10 repos)**: **4/4 Hottest identical** (`eclipse-collections`, `grpc-java` 464f, `thrift`, `tink-java`), 6 Normal (javac fallback), `1,169/5,912` native, `4,743` javac, `0` differ, `0` extra, `0` crashes.
- **`val_round2.tsv` (10 repos)**: **6/6 Hottest identical** (`commons-numbers`, `cyclops`, `freemarker` 573f, `jcodec`, `woodstox`, `zxing`), 3 Normal, **1 `rc=1` false-reject (`maven`)** — 5 errors (`UpgradeResult.java:48,55,62,79` and `MavenDIExtension.java:119`; 0 wrong bytes); `2,223/4,184` native, `1,961` javac.
- **`repos.tsv` Part 1 (62 repos)**: **52/52 Hottest identical**, 10 Normal, `3,361/5,575` (60.3%) native, `2,214` javac, `0` differ, `0` extra, `0` crashes (160.6s).
- **`repos.tsv` Part 2 (62 repos)**: **35/35 Hottest identical**, 25 Normal, **2 `rc=1` false-rejects (`commons-lang`, `commons-text`)** — both `WordUtils.java` calling varargs `char...` with `null`, broken by `langserve` `a1ce5c93` omitting `null` from `direct_arr` in `engine/sem/java_over.blood` (0 wrong bytes); `2,988/11,729` (25.5%) native, `8,741` javac (413.7s).
- **Not run on Track A.5**: `repos.tsv` Part 3 (61 repos, timed out at 600s), `val_round3.tsv` (cloned/deps cached, 0/10 refs built), Dialogflow `gcj/` ref + CPU comparison, `incfuzz.py`, JUnit suites, Bazel/Maven/Gradle builds, annotation processing enabled, Windows/macOS.

## 3. What is left

### A. Before the typed generator may go to `main`: wrong results — **DONE for JDK 24 baseline (promoted to `main`)**

1. **Done**: conditional using its own pattern variable, and `ON ? i : f` constant condition (`wip/conditionals`).
2. **Done**: joined cases of pattern switches (`wip/switches`).
3. **Done**: `vavr` crash fixed (`rc=0`, 52/91 native, 39 javac, 0 differ); `termux-app`, `pkl`, `spotbugs`, `Hystrix`, `canal`, `commons-configuration`, `jvm-sandbox`, `lettuce`, `log4j2`, `resilience4j`, `undertow`, `Sentinel` (1 LNT), `javaparser-java` (4 LNT), `vert.x` (1 LNT via `Gen.outside` `head_spot`), and `netty` (`VarHandleFactory.class` CP dedup via `poly_arg_key`, verified with black-box `javac 24` probe) are all **0 differ, 0 extra**.
4. **Pending re-check in Validation Round 1**: Google SDK cases 01, 04, 08 and 14 (`gcj/` harness ported; Linux ref17 + comparison next).
5. **Done for parity.py 8–25**: 0 false-accepts in 1,956 CLI and 1,956 worker results (invalid cases fall back to javac cleanly).
6. **Done**: `langserve` 3A gate passed and pushed to `main` (`6bcdb06d`); `redeye` pinned to `6bcdb06d` and promoted to `main`.

### B. Less for javac to do

1. Lombok natively (`wip/lombok`, langserve `work/java-lombok`): 12 of the 13 repositories above.
2. Processors: run them only if the sources use an annotation they support; let the JVM run only the processors and
   compile natively after (`wip/processors`).
3. Serializable lambdas, casts to several types, super calls of inner classes (`wip/generator`; it needs langserve
   `work/java-cast-anno` and still refuses 13 files with "lambda with several erasures").
4. Refusals in `parity.py`: valid programs at 17 and 21 that still `fallback` (mostly java25, java21 and java22).
5. Native error messages. Nearly all rejected programs are compiled again by javac to get its message.

### C. Same as javac in every version and flag

1. Output of the javac of JDK 17 to 23 and 25, which differs from that of 24 (`wip/javac-versions`; table in the
   `jdks` report). Release 25 has to be compared again with JDK 25.
2. Releases 8 to 16 in the switch code.
3. Flags: first `-version`, `--patch-module` and `-J`, which break Maven and Gradle; then `--source-path`, modules,
   `-h`, `--system` (`wip/options-1` to `-3`, langserve `work/java-paths`).
4. Warnings and `-Xlint` (langserve `work/java-lint`).

### D. Builds

1. Bazel JavaBuilder: `wip/bazel-verified` is the tree compared on 635 targets, `wip/bazel` its unfinished move to the new worker.
2. Worker: targets with several releases, and eviction (`wip/worker-evict-2`). `bazel test` has not been run on it.
3. Gradle and Maven, after the flags.

### E. Speed

1. Files are checked again when a class they need was not loaded: Dialogflow's 732 files are compiled 1,866 times. This
   is the largest known waste. langserve `work/pf-lead` loads classes named in full first, and that was not enough:
   all 732 still go round again. Next: print which classes are asked for.
2. Allocation: 24 million on Dialogflow, 80% freed almost at once. The patches are in `wip/harness` and `wip/perf-*`.
3. Shapes that get slow faster than they grow: nested generic calls, diamond interfaces, deep conditionals, long
   inheritance, many overloads (`scale` report).
4. Start-up, reading of class files and lexing (`wip/perf-start`, `wip/perf-front`, langserve `work/pf-*`).
5. Porting Error Prone checks. Feeding Error Prone from redeye would save at most about 29% of its CPU, so porting is the better way.

### F. Not looked at yet

These have no branch and mostly no test, so their size is unknown.

1. Other platforms. Linux x86-64 baseline now measured (see section 2). Platform bugs/issues found on Linux so far:
   - `MAX_ARG_STRLEN` (128 KiB per single argv element): long `-cp` must be passed via `@argfile` (fixed in `tools/corpus/corpus.py`).
   - `/var/empty` does not exist on Ubuntu (fixed in `tools/corpus/corpus.py` by using `$REDEYE_WORK/empty`).
   - `tools/parity.py` `StubHelper` wrote `--serve` port to the trailing `<pid>` arg instead of `<port_file>`, causing a 3s timeout per fallback (fixed).
   - `tools/harness/incbench.py` and `tools/harness/incfuzz.py` used `#!/usr/bin/env python3 -I`, which fails direct execution on Linux (`/usr/bin/env: 'python3 -I': No such file or directory`; fixed with `#!/usr/bin/env -S python3 -I`).
   - `tools/corpus/gcj/prof.sh` unconditionally ran `/usr/bin/time -v` when `perf` is unavailable, failing silently if GNU `time` is not installed (fixed with GNU `time` check and plain fallback).
   - `tools/corpus/pq.sh` called `proc.wait()` after `os.wait4()`, masking non-zero exit codes as `0`, and did not `mkdir -p "$WORK"` before `mktemp -d` (fixed).
   - `tools/parity.py` `find_jdks()` did not fall back to `javac` on `PATH` when `JAVA_HOME` is unset and the JDK lives outside standard directories (fixed).
   - Remaining caveats: `tools/corpus/gcj/run.py`, `run2.py`, `red.py`, and `case.sh` pass `cp` as a single argv element to external `gp-f` (can hit Linux 128 KiB `MAX_ARG_STRLEN` on large classpaths); `tools/corpus/corpus.py` `write_cp_argfile()` does not quote spaces or substitute an empty dir when `cp` is empty; `tools/corpus/gcj/sana.py` parses macOS `sample` output only (no Linux `perf report` analyzer); `corpus.py`, `incbench.py`, and `gcj/common.py` parse `JAVA_VERSION="1.8..."` as major version `1` instead of `8`.
   - Windows not yet tested.
2. The compiler API: tools that call javac inside a JVM (`javax.tools`, `JavacTask`, `-Xplugin`) and not as a command.
   Decide which of them redeye serves, and how.
3. Real annotation processing. The 185 repositories were compared with it turned off, so they say nothing about Dagger,
   AutoValue and the like. Compare them again with the processors of their own builds.
4. Exact diagnostics: wording, order, the limits `-Xmaxerrs` and `-Xmaxwarns`, exit codes, and which stream they go to.
5. Extremes: very deep nesting, methods and constant pools over the limits of the class file, unusual encodings, and
   memory on very large targets.
6. Shipping: release binaries, CI that runs the checks of section 4, and a switch that sends everything to javac when
   redeye gets something wrong.
7. The comparison setup. Parameterized `tools/corpus/corpus.py` (`sync`, `cp`, `ref`, `rd`) and `tools/corpus/results.tsv`
   are now in place; `pq.sh` and `gcj/` still need porting from `wip/harness`.
8. The `wip/*` branches need a review before use: what is in them is known only from their names and commit messages.

### G. Tidying

Run `wip/gen-tests` (63 tests, never run), remove the old `emit`, and choose a licence. Nothing here may be taken from the
source of javac, which is GPL: only from the specifications, `javap`, class files and experiments.

## 4. How we know it is right

From strongest and cheapest to slowest. Each catches what the ones above cannot.

| Check | What it shows | Pass |
|---|---|---|
| `blood test` | what was fixed stays fixed | all pass; the second run executes 0 |
| `tools/oracle.py`, `tools/parity.py` | accepts, rejects, code and output on small cases, each release, command line and worker | 0 mismatches; `fallback` counted apart |
| the 185 repositories (`rd.py`) | class files on real code | 0 differ, 0 extra; files sent to javac do not rise |
| Google SDK (`gcj/`) | the same on large generated code | the same |
| random programs, against javac | what nobody thought of | no wrong code, nothing wrongly accepted or rejected |
| random edits in the worker (`incfuzz.py`) | an incremental build equals a clean one | 0 differ |
| upstream JUnit suites | the classes run | the same tests pass as with javac |
| Bazel, Maven, Gradle | it is a drop-in | the build is green and the jars are equal |

Rules:

- Equal bytes is the measure: it needs no judgement. `javap -v` or a passing test suite is weaker and is reported as such.
- **A file that javac compiled is no evidence.** Always report the tier and the number of files that went to javac.
- When uncertain, the generator refuses the file. A refusal costs time; wrong code is a bug that stops a release.
- Compare with the javac of the JDK that is being replaced, not always with 24.

Done means:

- all of these pass for releases 8 to 25 on `main`, on Linux and macOS;
- only annotation processors and plugins start a JVM;
- new repositories and random programs, not seen before, turn up no wrong code for a long stretch. The list in section 3 holds only what is
  known; most bugs so far were found by running new code, so expect more;
- the speed target is met. **Proposed, to be decided:** a third of the CPU of a warm javac on Dialogflow. Today it is only
  a little less than warm. Without a number, "maximal performance" can never be finished.

It is useful before that: files it is not certain of go to javac, so it can be tried once 3A is done.

## 5. The work loop

1. **Pick** the failure with the highest rank: wrong code, then invalid code accepted, then valid code rejected, then files
   refused (most files first), then speed.
2. **Reduce** it to a few lines and put it in `tools/parity_cases`. See it fail.
3. **Find the owner.** Types, overloads and errors belong to langserve; bytecode belongs to `gen/`. Never check types here.
4. **Fix the cause**, not the case, and add a pure unit test that is cached.
5. **Check**: the unit tests, `parity.py --only` the group, then the 185 repositories. Differences must be 0 and refusals no higher.
6. **Merge one thing at a time**: rebase, run step 5 on the merged tree, push. langserve first, then its `rev` here.
7. **Every tenth merge, and before a release**: the Google SDK, JUnit suites, Bazel, and random programs.

For speed the loop is: profile, change one thing, and keep it only if `pq.sh` shows fewer instructions and 0 different
classes. Count instructions, not seconds, since the machine is seldom idle.

Two lessons from this round: at most three or four jobs at once, since with more the build queue starved them all; and
merge small and often, since most of the branches above are work that was never merged.

**Start with:** 3A in the order given, then `work/merge` to `main`, then the repeated checking (E1) and Lombok (B1).

## 6. For the next session: keep validating

Fixing the list in section 3 is half of the work. The other half is to keep running code that redeye has not seen, since
that is where the unknown bugs are. Do both: when the known failures of a level are fixed, widen the net, then fix again.

### Set up (once)

- [ ] Read this file, then build `work/merge` and see that section 2 still holds. If a number is worse, that comes first.
- [ ] Make the 185 repositories again from `tools/corpus/repos.tsv` (address, revision, release, number of files), outside
      temporary folders, and the reference output with `corpus.py ref` from `wip/harness`.
- [ ] Bring the harness from `wip/harness` into `tools/`, without fixed paths, with one command that prints the table of section 2.
- [ ] Keep each result in a file in the repository: date, revisions of redeye and langserve, JDK, files native, files to
      javac, classes that differ. Then a step back is seen at once.

### What the 185 repositories do not show

The reference is the largest set of a repository's main sources that javac compiles without its build. So these are missing:

- [ ] test sources, examples and benchmarks, which use the language in other ways (many lambdas, local and nested classes);
- [ ] `module-info.java` and `package-info.java`;
- [ ] files that need generated sources or a dependency that was not in the local caches. Use the real class path of the build;
- [ ] annotation processors, turned off for all;
- [ ] each repository at other releases than its own: take 8, 11, 17, 21 and 25 where javac accepts the sources;
- [ ] other flags: `-g`, `-g:none`, `-parameters`, `-Xlint:all`, `-Werror`, `--enable-preview`;
- [ ] the worker: the same repositories through it, clean and after edits.

### More code to test against

Add about ten at a time to `repos.tsv`, chosen for what is weak and not for being popular. None of these is in the list yet:

| To find bugs in | Candidates |
|---|---|
| very large code | Elasticsearch, Apache Kafka, Flink, Spark's Java parts, Hadoop, Cassandra, Lucene |
| the newest language: records, sealed types, patterns | Trino, Helidon 4, the tests of JUnit 6 |
| hard generics and inference | jOOQ, Eclipse Collections, StreamEx, Cyclops, Reactor |
| annotation processors | Micronaut, Quarkus, Hibernate ORM, the tests of AutoValue and Dagger (their main sources are in already) |
| modules | JavaFX, Helidon, Eclipse Jetty |
| Bazel builds | Bazel, gRPC Java, Protocol Buffers, Tink |
| Maven and Gradle builds | Spring Framework, Spring Boot, Maven and Gradle themselves |
| generated code | the rest of the Google SDK, AWS SDK v2, ANTLR grammars, Thrift |

- [ ] Before adding one, check its licence allows a reduced case to be kept here; else write the case anew.
- [ ] Do not test with the JDK's own sources: they are GPL, and nobody who works on this should be reading them.

### Repeat these on every candidate for `main`

- [ ] `parity.py` for all releases, 8 to 25, command line **and** worker. Only 17 and 21 on the command line were run on the last build.
- [ ] Release 25 against JDK 25; then 17 and 21 against the javac of their own JDK.
- [ ] The Google SDK: all of its modules, not only a sample.
- [ ] JUnit suites. Unfinished: commons-lang, commons-pool, commons-collections, RoaringBitmap, Guava, Vavr (it needs its processor).
      Run commons-io with javac again too, whose run timed out.
- [ ] The 635 Bazel targets, and `bazel test`.
- [ ] Random programs, with new seeds each time. Add what they cannot make yet: generic methods, inner classes, switch patterns.
- [ ] Random edits in the worker, compared with a clean build.

### Try to break it

- [ ] Reduce every difference and refusal from new code to a case in `tools/parity_cases`, also when it is not fixed at once.
- [ ] Change valid programs a little so that javac rejects them (another type, a missing `return`, a removed `throws`),
      and see that redeye rejects them on the same line. Six of the known failures are of this kind.
- [ ] Load every class with verification on (`-Xverify:all`), also where the bytes are equal.
- [ ] After each fix ask what else has the same cause, and test two or three neighbours of the case.

### When a round is over

A round is: ten new repositories, one run of the list above, and all wrong code from it fixed. Write in this file what
was run, what was not, and what was found. Stop widening after **three rounds in a row** without wrong code or a program
wrongly accepted; what is left then is speed and refusals.
