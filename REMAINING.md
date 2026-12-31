# Redeye: what is left, how we know it is right, how we work

State of 2026-12-31, when work stopped. `identical` means the class file is byte for byte that of javac 24.

## 1. Where the code is

| Where | What | State |
|---|---|---|
| redeye `main` | the old emitter; the typed generator (`gen/`) is there but the command does not use it | does not have the known wrong code below, which is in the new generator |
| redeye `work/merge` | the command on the typed generator, warm incremental worker | builds, 133/133 unit tests; measured in section 2; **not for `main` before section 3A is done** |
| langserve `work/java-merge` (`efa4e207`) | the typechecker `work/merge` is pinned to | 585 of 587 tests named java pass, the two that fail (`java-rpc` in `adapters/`) also fail on langserve `main`; the full gate of langserve has not finished on it |
| redeye `wip/*`, langserve `work/java-*`, `work/pf-*` | unfinished pieces, one branch each | saved as they were: not reviewed, mostly not tested |
| redeye `wip/harness` | scripts, reports, failing cases, untested speed patches | paths replaced by `$REDEYE_WORK` and `$HOME`: needs mending before it runs |

## 2. Measured on `work/merge`

**185 open source repositories**, annotation processing off, each at its own release, JDK 24:

Previous machine (macOS arm64, 29,184 files):

| | Repositories | Identical |
|---|---:|---:|
| all native (Hottest) | 140 | 139 |
| native, javac for the files refused | 32 | 30 |
| all by javac (Normal) | 13 | not evidence about redeye |

26,948 of 29,184 files (92%) were compiled natively. One class file differs in each of termux-app, pkl and spotbugs.
12 of the 13 go to javac because of Lombok, mockito because of one method the checker is not certain of.

Current machine baseline (Linux x86-64, JDK 24.0.2, 1,518 Maven JARs, 34,874 files — +5,690 more files compiled):

| | Repositories | Identical |
|---|---:|---:|
| all native (Hottest) | 126 | 122 |
| native, javac for the files refused | 40 | 32 |
| all by javac (Normal) | 18 | not evidence about redeye |
| crash (`rc=101`) | 1 (`vavr`) | 0 (433 classes missing) |

30,846 of 34,874 files (88.4%) were compiled natively; 4,028 went to javac. 0 extra classes. 18 native classes differ across
12 repos: the 3 known (`termux-app` 1, `pkl` 1, `spotbugs` 1) plus 9 on newly-compilable files (`Hystrix` 2, `canal` 1,
`commons-configuration` 1, `jvm-sandbox` 1, `lettuce` 5, `log4j2` 1, `netty` 1, `resilience4j` 1, `undertow` 2), plus
`vavr` crashing with `bounds_check` in `langserve.Index.sym` (`index 4294967295`).

**Google Dialogflow** (732 files): 2,320 classes identical, 9.4 s of CPU (macOS arm64; not yet re-measured on Linux). A
slightly earlier build took 8.6 s where a cold javac took 27.4 s and a warm one 9.9 s: about 3x less CPU than cold, only
a little less than warm.

**Suites of this repository (Linux x86-64)**:
- `blood test`: 133/133 pass (`redeye.gen` second run `executed=0`; 7 host/FS tests re-run on stock Blood 0.0.25).
- `oracle.py` (JDK 24): 30/30 PASS.
- `parity.py` (JDK 25 reference, 0 unverified), releases 17 and 21, CLI **and** worker: 614 results each, 347 agree
  natively, 256 fallback (prove nothing), 11 false-accept (the 6 known invalid programs).
- `parity.py`, releases 8–25, CLI **and** worker: 5,526 results each; releases 8–16 are 100% fallback (307/307 each);
  1,577 agree natively, 3,899 fallback, 50 false-accept (the same 6 cases), 0 crash/false-reject/bad-bytecode/wrong-output.
  Exact instructions 10,672/10,690; exact line numbers 10,672/10,690.

**From earlier builds, to be repeated**: 635 Bazel targets with 0 of 1,866 classes different; 19 upstream JUnit suites,
72,363 tests, no difference from javac, with some files compiled by javac.

## 3. What is left

### A. Before the typed generator may go to `main`: wrong results

1. Wrong code: a conditional whose branch uses its own pattern variable, and `ON ? i : f` with a constant condition and
   mixed numeric types (`wip/conditionals`).
2. Wrong code: joined cases of pattern switches (`wip/switches`).
3. Crash in `vavr` (`rc=101`, `langserve.Index.sym` bounds_check on `NONE`). The class that differs in termux-app, in
   pkl (a missing or extra `checkcast`) and in spotbugs; three cases around extension of generic types; plus the 9 newly
   exposed differing repos on the wider Linux classpath (`Hystrix`, `canal`, `commons-configuration`, `jvm-sandbox`,
   `lettuce`, `log4j2`, `netty`, `resilience4j`, `undertow`). Partly in langserve `work/java-typed-fixes-4`.
4. Google SDK cases 01, 04, 08 (classes differ) and 14 (valid code refused since the last speed change); in `wip/harness`.
5. Invalid programs accepted: `FallThroughPattern`, `ArrayDimMissing`, `KeywordAsName`, `TryAlone`, `UnclosedComment`,
   `VarargsNotLast` in `tools/parity_cases`; an ambiguous method reference and a pattern in `do … while` (fuzzer).
6. The gate of langserve on `work/java-merge`, then langserve `main`, then the `rev` here.

### B. Less for javac to do

1. Lombok natively (`wip/lombok`, langserve `work/java-lombok`): 12 of the 13 repositories above.
2. Processors: run them only if the sources use an annotation they support; let the JVM run only the processors and
   compile natively after (`wip/processors`).
3. Serializable lambdas, casts to several types, super calls of inner classes (`wip/generator`; it needs langserve
   `work/java-cast-anno` and still refuses 13 files with "lambda with several erasures").
4. Refusals in `parity.py`: 39 of the results for valid programs at 17 and 21 are still `fallback`, mostly java25, java21 and java22.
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
   - `ap/live.blood` `detect_java_home()` checks `JAVA_HOME`, `~/.local-jdks`, `/usr/libexec/java_home`, and `/usr` — does not scan `/usr/lib/jvm/*` when `JAVA_HOME` is unset.
   - `-implicit:none` is not forwarded to javac in Normal fallback (exposed when GWT source-bearing jars were on `-cp`).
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
