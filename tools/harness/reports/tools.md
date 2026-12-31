# Using `redeye` in Place of `javac` in Maven and Gradle

All experiments were run on macOS (`aarch64`) with JDK 24.0.2 (`$HOME/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home`), Apache Maven 3.9.12 (`~/.m2/wrapper/dists/apache-maven-3.9.12-bin/...`), Gradle 9.9.4 (`~/.gradle/wrapper/dists/gradle-9.9.4-bin/...`), and `redeye 0.1.0` copied to `$REDEYE_WORK/neon/tools/rd-l`.

Artifacts in `$REDEYE_WORK/neon/tools/`:
- `make-redeye-jdk.sh` — builds a fake JDK 24 directory (`redeye-jdk/`) with `bin/javac` wrapping `rd-l`.
- `toolchains.xml` — Maven JDK toolchain pointing at `redeye-jdk/`.
- `redeye.init.gradle` / `redeye-rel17.init.gradle` — Gradle init scripts routing all `JavaCompile` tasks to `redeye-jdk/bin/javac`.
- `compare_classes.py` — byte-for-byte `.class` tree comparator.
- `probe_options.sh`, `probe_options2.sh`, `test_maven_modes.sh`, `test_gradle_modes.sh`, `run_maven_compare.sh`, `run_gradle_one.sh` — test harnesses.

---

## 1. Fake-JDK Script & Shortest Working Setups

### Fake JDK directory (`make-redeye-jdk.sh`)

`./make-redeye-jdk.sh` creates `redeye-jdk/` containing symlinks to every top-level entry of JDK 24 (`conf`, `include`, `jmods`, `legal`, `lib`, `man`, `release`), a real `bin/` directory symlinking every tool in JDK 24 `bin/` except `javac`, and a shell wrapper at `redeye-jdk/bin/javac` that:
1. Exports `JAVA_HOME=$HOME/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home` so `rd-l` finds JDK 24 jmods and its real `javac` fallback without recursing.
2. Delegates pure `-version` / `--version` probes to real `javac` (unless `REDEYE_RAW_VERSION=1`), because `maven-compiler-plugin` crashes with `NullPointerException` on `redeye 0.1.0` (see §5.1).
3. Optionally logs all arguments and `@argfile` contents to `$REDEYE_LOG`, then `exec`s `rd-l "$@"`.

### Shortest setup that works — Maven

**Option A: CLI properties (zero POM edits, when the POM does not override `<fork>`/`<executable>`)**
```bash
JAVA_HOME=$HOME/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home \
mvn -o clean test-compile \
  -Dmaven.compiler.fork=true \
  -Dmaven.compiler.executable=$REDEYE_WORK/neon/tools/redeye-jdk/bin/javac
```
*Caveat*: Parent POMs can bind `<fork>` and `<executable>` to custom properties. `commons-parent:108` binds `<fork>${commons.compiler.fork}</fork>` and `<executable>${commons.compiler.javac}</executable>`, silently ignoring `-Dmaven.compiler.fork` / `-Dmaven.compiler.executable`; those projects require `-Dcommons.compiler.fork=true -Dcommons.compiler.javac=...`.

**Option B: Maven JDK Toolchain (works without `fork=true` or `executable`, requires `-t toolchains.xml` + `<jdkToolchain>` in `maven-compiler-plugin`)**
```bash
mvn -o -t toolchains.xml clean compile
```
Verified on `synth-maven-tc`: Maven logged `Toolchain in maven-compiler-plugin: JDK[.../redeye-jdk]`, forked automatically, invoked `redeye-jdk/bin/javac` (`invoked=2`: `-version` + compile), and compiled in `[redeye] tier=Hottest`.

**What does NOT work in Maven:**
- `JAVA_HOME=.../redeye-jdk mvn compile` (in-process default): uses `ToolProvider.getSystemJavaCompiler()`, never touches `bin/javac`.
- `JAVA_HOME=.../redeye-jdk mvn compile -Dmaven.compiler.fork=true` (without `executable`): **`invoked=0`**. Because `redeye-jdk/bin/java` is a symlink to real JDK 24, the JVM resolves `System.getProperty("java.home")` to the real JDK 24, and `plexus-compiler-javac` spawns `$java_home/bin/javac` instead of `redeye-jdk/bin/javac`.
- Raw `rd-l` without the `-version` shim: crashes `maven-compiler-plugin:3.16.0` with `NullPointerException` (§5.1).

### Shortest setup that works — Gradle

**Init script (zero `build.gradle` edits, works for both Groovy and Kotlin DSL projects, works with raw `rd-l` without a `-version` shim):**
```groovy
// redeye.init.gradle
allprojects {
    tasks.withType(JavaCompile).configureEach {
        options.fork = true
        options.forkOptions.executable = "$REDEYE_WORK/neon/tools/redeye-jdk/bin/javac"
    }
}
```
```bash
gradle --no-daemon --offline --init-script redeye.init.gradle clean compileJava compileTestJava
```
(In Kotlin DSL `build.gradle.kts` directly: `options.isFork = true; options.forkOptions.executable = "..."`.)

*Toolchain caveat*: If the project configures `java { toolchain { languageVersion = JavaLanguageVersion.of(17) } }` (as `spring-petclinic` does), setting `forkOptions.executable` overrides the toolchain's `javaCompiler` and Gradle falls back to the daemon JDK's `-source`/`-target` (24, classfile v68), which a JDK 17 test JVM rejects. Adding `options.release = 17` in the init script fixes this.

**What does NOT work in Gradle:**
- `JAVA_HOME=.../redeye-jdk gradle ...` (even with `options.fork = true`): **`invoked=0`** (same symlinked `java.home` resolution as Maven).
- Gradle Java Toolchain (`-Porg.gradle.java.installations.paths=.../redeye-jdk -Porg.gradle.java.installations.auto-detect=false`, even with `options.fork = true`): **`invoked=0`**. Gradle probes `bin/java` and resolves `java.home` through the symlink to real JDK 24.

---

## 2. Project Results (3 Maven, 3 Gradle)

All comparisons ran offline (`mvn -o` / `gradle --offline`) after warming caches, with both `javac` and `redeye` invoked in forked mode.

### Maven Projects

| Project | Sources | `javac` (forked) | `redeye` (with `-version` shim) | `REDEYE_TRACE=1` tiers | Byte-for-byte `.class` diff | Unit tests (compiled with `redeye`) |
|---|---|---|---|---|---|---|
| **commons-csv** (default `--release 8`) | 13 main, 49 test | exit 0, 36.50s | exit 0, 38.37s (raw `rd-l`: NPE) | main: `Normal`, test: `Normal` (both `--release 8`) | main: **23/23 identical**; test: **96/96 identical** | *(run under `--release 17` below)* |
| **commons-csv** (`-Dcommons.compiler.release=17`) | 13 main, 49 test | exit 0, 27.67s | exit 0, **20.82s** | main: **`Hottest`**, test: `Normal` | main: **22/22 identical**; test: **95/95 identical** | **1766 run, 0 fail, 0 err, 11 skip** (`BUILD SUCCESS`) |
| **commons-cli** (default `--release 8`) | 38 main, 52 test | exit 0, 27.60s | exit 0, 36.26s (raw `rd-l`: NPE) | main: `Normal`, test: `Normal` (both `--release 8`) | main: **58/58 identical**; test: **72/72 identical** | **1576 run, 0 fail, 0 err, 61 skip** (`BUILD SUCCESS`) |
| **jsoup** (MR-JAR: Java 8 + Java 11 module overlay) | 105 main, 111 test | exit 0, 49.33s | **exit 1**, 13.68s (failed in `compile-java11-overlay`) | pkginfo: `Normal`, java8: `Normal`, java11: `Normal` (failed) | java8 main: **343/343 identical**; java11 overlay: **0/5** (failed on `--patch-module`); test: not reached | Not run (compile failed) |

Commands used (example for `commons-csv`):
```bash
JAVA_HOME=$JDK24 REDEYE_TRACE=1 mvn -o -B clean test-compile \
  -Dcommons.compiler.fork=true -Dcommons.compiler.javac=$WORKDIR/redeye-jdk/bin/javac \
  -Drat.skip=true -Dcheckstyle.skip=true -Dspotbugs.skip=true -Denforcer.skip=true -Djacoco.skip=true -Dspdx.skip=true
```
Why `commons-csv` / `commons-cli` fell back to `tier=Normal` at default settings: `commons-parent` passes `--release 8`, and `redeye -verbose` reports `[redeye] Hottest -> Normal: -source 8 has not been compared with javac yet`. Overriding `-Dcommons.compiler.release=17` on `commons-csv` exercised `redeye`'s native `tier=Hottest` path on main sources, cut total build time from 27.67s to 20.82s, produced 22/22 byte-for-byte identical `.class` files, and passed all 1766 unit tests.

Why `jsoup` failed: `compile-java11-overlay` passes `--patch-module org.jsoup=.../target/classes`. `redeye` prepended `$PWD/` to the option value, causing `javac` to exit 2 with `error: bad value for --patch-module option` (§5.2).

### Gradle Projects

| Project | DSL / Scope | `javac` (forked) | `redeye` (`--init-script`) | `REDEYE_TRACE=1` tiers | Byte-for-byte `.class` diff | Unit tests (compiled with `redeye`) |
|---|---|---|---|---|---|---|
| **spring-petclinic** | Groovy (`compileJava`, `compileTestJava`) | exit 0, 1m35s (incl. `cyclonedxBom`) | exit 0, 48.06s (excl. `cyclonedxBom`/`processResources`) | main: **`Hottest`** (`-parameters`), test: `Normal` | **53/53 identical** (25 main + 28 test) | With `options.release=17`: **12/12 passed** (`ValidatorTests`, `PetTypeFormatterTests`, `PetValidatorTests`, 0 fail) |
| **roaringbitmap** | Kotlin (`build.gradle.kts`, `:roaringbitmap`) | exit 0, 78.09s | **exit 1**, 47.92s (failed in `:compileModuleInfoJava`) | main: `Normal` (`--release 8`), module-info: `Normal` (failed) | main: **192/192 identical**; module-info & test: not reached (`--patch-module` failure) | Not run (compile failed) |
| **agrona** | Groovy (`:agrona:compileJava`, `:compileGeneratedJava`) | exit 1, 55.13s (`:compileGeneratedJava` `-Werror` on missing `build/resources/main` after `clean`) | exit 1, 42.29s (identical `-Werror` failure) | main: `Normal` (`-Xlint:all -Werror`), generated: `Normal` | raw compiler output (`javaByteBuddyRaw`): **242/242 identical**; ByteBuddy post-processed `java/main`: 249/250 identical (only `UnsafeApi.class` differs due to ByteBuddy's random `$original$<8chars>` method suffix) | Not run |

*Note on a 4th Gradle candidate (`retrofit`)*: `retrofit` applies `net.ltgt.errorprone` alongside `-target 8`. Enabling `options.forkOptions.executable` (even pointing at real JDK 24 `javac`) fails with `error: option --add-exports not allowed with target 8` / `error: option --add-opens not allowed with target 8`, because ErrorProne's flags conflict with `-target 8` under an external `javac` executable.

---

## 3. Options Passed by Maven & Gradle and How `redeye` Handled Them

Logged via `REDEYE_LOG` across the 6 projects plus `probe_options.sh` / `probe_options2.sh`:

| Option | Seen in | `redeye` tier | Behavior vs `javac` |
|---|---|---|---|
| `@argfile` (unquoted & fully-quoted Plexus style) | Maven (`JavacCompiler*arguments`), Gradle (`java-compiler-args.txt`) | `Hottest` | Works; unquotes tokens and reads file list properly. |
| `-d <dir>` | Maven, Gradle | `Hottest` | Identical. |
| `-classpath` / `-cp` (incl. `""` and trailing `:`) | Maven, Gradle | `Hottest` | Identical. |
| `-s <dir>` (generated sources dir) | Maven, Gradle | `Hottest` | Identical when no processors run. |
| `-h <dir>` (native headers) | Gradle (always passed) | `Hottest` if no `native` methods; `Normal` if `native` method present | Identical (generates `.h` via `Normal` fallback when needed). |
| `-g`, `-g:none` | Maven (`-g`), Gradle (`-g`) | `Hottest` | Identical. |
| `-parameters` | Gradle (`spring-petclinic`) | `Hottest` | Identical. |
| `-encoding UTF-8` | Maven, Gradle | `Hottest` | Identical. |
| `-proc:none` | Maven, Gradle | `Hottest` | Identical. |
| `-proc:only` | Probe | `Normal` | Identical (including warning & exit code). |
| `-processorpath <dir>` | Probe | `Hotish` | Identical `.class` output on clean probe. |
| `-Akey=val` | Probe | `Normal` | Identical. |
| `-XDuseUnsharedTable=true` | Gradle (always passed) | `Hottest` | Accepted natively. |
| `-sourcepath <dir>` | Maven, Gradle (`""`) | `Hottest` if empty or all `.java` under it are listed; `Normal` otherwise (`sources of -sourcepath that are not given`) | Identical. |
| `--release 17`, `21`, `24` | Maven, Gradle | `Hottest` | Identical. |
| `--release 8`, `11` | Maven (`commons-csv`, `commons-cli`, `jsoup`), Gradle (`roaringbitmap`) | `Normal` (`-source N has not been compared with javac yet`) | Identical. |
| `-source 17 -target 17` | Probe, Gradle | `Hottest` | **Differs**: omits `javac`'s `[options]` warning unless `-Werror` is set (§5.4). |
| `--module-path` | Maven (`jsoup`), Probe | `Normal` | Identical when not combined with `--patch-module`. |
| `--patch-module <mod>=<path>` | Maven (`jsoup`), Gradle (`roaringbitmap`) | `Normal` (fails) | **Broken**: prepends `$PWD/` to `<mod>=<path>`, exit 2 (§5.2). |
| `-Xlint:...` | Maven (`jsoup`), Gradle (`roaringbitmap`, `agrona`) | `Normal` | Identical warnings and exit codes. |
| `-Werror` | Gradle (`agrona`), Probe | `Normal` | Identical (fails with exit 1 on warnings). |
| `-deprecation` | Gradle (`roaringbitmap`, `agrona`), Probe | `Normal` | Identical. |
| `-nowarn` | Probe | `Hottest` | **Differs**: omits `Note: ... uses or overrides a deprecated API that is marked for removal` (§5.4). |
| `-Xpkginfo:always` | Maven (`jsoup`) | `Normal` (`option -Xpkginfo:always`) | Identical. |
| `-implicit:none` | Probe | `Hottest` | Identical. |
| `-verbose` | Probe | `Hottest` | **Differs**: prints `[redeye] ...` instead of `javac` `[parsing ...]/[wrote ...]`, and prints `major=65` even when emitting classfile v68 (§5.5). |
| `-version` / `--version` | Maven (always) | Native (`redeye 0.1.0`) | **Broken for Maven**: prints `redeye 0.1.0`, causing Maven NPE (§5.1). |
| `-J<flag>` (e.g. `-J-Xmx512m`) | Maven (`maxmem`), Gradle (`forkOptions.memoryMaximumSize`) | `Normal` (fails) | **Broken**: `error: invalid flag: -J-Xmx512m`, exit 2 (§5.3). |

---

## 4. Exit Codes and Plugin Parsing of Errors & Warnings

Tested on `synth-maven` (Maven 3.9.12 + `maven-compiler-plugin:3.16.0`) and `synth-gradle` (Gradle 9.9.4):

- **Compile errors (syntax & type errors)**: `redeye` falls back to `tier=Normal` (`javac`), returns exit code `1`, and emits the exact `javac` diagnostic format on `stderr`.
  - Maven parses it identically to `javac`: `[ERROR] .../Broken.java:[3,13] incompatible types: String cannot be converted to int` and fails the build.
  - Gradle displays the exact error line and fails the build.
  - `REDEYE_TRACE=1` (`[redeye] tier=Normal` on stderr) did **not** break either plugin's parser (Maven logged it as `[INFO] [redeye] tier=Normal`).
- **Warnings with `-Xlint` / `-Werror` / `-deprecation`**: `redeye` falls back to `tier=Normal` (`javac`), so Maven (`[WARNING]`), Gradle, and `-Werror` (exit 1) behave identically to `javac`.
- **Default warnings without `-Xlint` / `-Werror`** (e.g., `new Integer(1)` deprecated for removal): `redeye` stays in `tier=Hottest` and emits **no warning**, so Maven reports 0 warnings where `javac` reports `[WARNING] .../Warn.java:[3,33] [removal] Integer(int) in Integer has been deprecated and marked for removal`, and Gradle prints nothing.

---

## 5. Everything That Did Not Work Like `javac` (with Minimal Reproductions)

### 5.1 `-version` / `--version` prints `redeye 0.1.0` -> crashes Maven with `NullPointerException`
**Repro:**
```bash
JAVA_HOME=$HOME/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home \
  $REDEYE_WORK/neon/tools/rd-l -version
# Output: redeye 0.1.0   (javac outputs: javac 24.0.2)
```
In Maven (`maven-compiler-plugin:3.16.0`, `commons-csv` / `commons-cli` / `jsoup` with `REDEYE_RAW_VERSION=1`):
```text
Caused by: java.lang.NullPointerException
    at java.util.concurrent.ConcurrentHashMap.putVal (ConcurrentHashMap.java:1023)
    at java.util.concurrent.ConcurrentHashMap.put (ConcurrentHashMap.java:1018)
    at org.codehaus.plexus.compiler.javac.JavacCompiler.getOutOfProcessJavacVersion (JavacCompiler.java:277)
```
`plexus-compiler-javac` parses `javac <version>` and stores it in a `ConcurrentHashMap`; `null` throws NPE before compilation begins.

### 5.2 `--patch-module <mod>=<path>` is corrupted by prepending `$PWD/` -> breaks JPMS builds in both Maven and Gradle
**Repro:**
```bash
mkdir -p /tmp/repro_patch/src/p /tmp/repro_patch/out
echo 'package p; public class A {}' > /tmp/repro_patch/src/p/A.java
echo 'module m { exports p; }' > /tmp/repro_patch/src/module-info.java
cd /tmp/repro_patch
JAVA_HOME=$HOME/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home \
  $REDEYE_WORK/neon/tools/rd-l \
  -d out --patch-module "m=$PWD/out" src/module-info.java src/p/A.java
```
- `javac`: exit `0`.
- `redeye`: exit `2`, `tier=Normal`, stderr:
  `error: bad value for --patch-module option: '/tmp/repro_patch/m=/tmp/repro_patch/out'`
- Hit in real builds on **jsoup** (`compile-java11-overlay`) and **roaringbitmap** (`:roaringbitmap:compileModuleInfoJava`).

### 5.3 `-J<vm-option>` fails with exit code 2 -> breaks Maven `maxmem` and Gradle `forkOptions.memoryMaximumSize`
**Repro:**
```bash
echo 'public class H {}' > /tmp/H.java
JAVA_HOME=$HOME/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home \
  $REDEYE_WORK/neon/tools/rd-l -J-Xmx256m -d /tmp /tmp/H.java
```
- `javac`: exit `0`.
- `redeye`: exit `2`, `tier=Normal`, stderr: `error: invalid flag: -J-Xmx256m`.
- Reproduced through both build tools:
  - Maven: `mvn -o compile -Dmaven.compiler.fork=true -Dmaven.compiler.executable=... -Dmaven.compiler.maxmem=512m` -> `BUILD FAILURE` (`error: invalid flag: -J-Xmx512m`).
  - Gradle: `options.forkOptions.memoryMaximumSize = '512m'` -> `BUILD FAILED` (`error: invalid flag: -J-Xmx512m`).

### 5.4 Default warnings and notes are suppressed on `tier=Hottest`
**Repro:**
```bash
cat > /tmp/WarnRemoval.java <<'EOF'
public class WarnRemoval {
    public Integer f() { return new Integer(1); }
}
EOF
javac -d /tmp /tmp/WarnRemoval.java          # emits: warning: [removal] Integer(int) ... (1 warning)
rd-l  -d /tmp /tmp/WarnRemoval.java          # tier=Hottest, emits nothing (0B stderr)
```
Same omission observed for:
- `-source 17 -target 17` without `--release`: `javac` emits `warning: [options] location of system modules is not set...`; `redeye` emits nothing.
- Unchecked conversion without `-Xlint`: `javac` emits `Note: ... uses unchecked or unsafe operations`; `redeye` emits nothing.
- `-nowarn` on deprecated-for-removal API: `javac` still emits `Note: ... uses or overrides a deprecated API that is marked for removal`; `redeye` emits nothing.
(Adding `-Werror` or `-Xlint:...` triggers `tier=Normal` and restores identical output.)

### 5.5 `-verbose` output format and reported `major` version
**Repro:**
```bash
JAVA_HOME=$HOME/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home \
  $REDEYE_WORK/neon/tools/rd-l -verbose -d /tmp /tmp/H.java
```
- `javac` prints `[parsing started ...]`, `[loading ...]`, `[wrote ...]`, `[total ...ms]`.
- `redeye` prints `[redeye] tier=Hottest major=65 reason=pure native redeye fast path: no annotation processors or plugins (zero JVM)` and `[redeye] emitted 1 class file(s)`.
- Note: `-verbose` logged `major=65` (Java 21) even though `javap -v` confirmed the emitted `Hello.class` actually had `major version: 68` (Java 24), matching `javac`.

---

## 6. What Was Not Checked or Finished

- **Unit tests on larger/failing projects**: Unit tests were run and passed on `commons-csv` (1766 tests), `commons-cli` (1576 tests), and `spring-petclinic` (12 pure unit tests; full Spring Boot integration tests were not run). Unit tests were not run on `jsoup` or `roaringbitmap` (blocked by the `--patch-module` failure) or `agrona` (blocked by `:compileGeneratedJava` `-Werror` after `clean`).
- **Real annotation processors (e.g., Lombok, Immutables, AutoValue, Dagger, MapStruct)**: `-processorpath` was only probed with an empty directory (`tier=Hotish`), not with an active processor generating sources into `-s`.
- **JDK 25**: All runs used JDK 24 as required for `rd-l`; JDK 25 was not tested.
- **Alternative fake-JDK `bin/java` wrapper (non-symlink)**: We did not test whether replacing the `bin/java` symlink with a hard copy or launcher shim changes `java.home` resolution for `JAVA_HOME=redeye-jdk` / Gradle Toolchains (on macOS, copying `bin/java` requires its sibling `lib/libjli.dylib` to be real or rpath-reachable).
