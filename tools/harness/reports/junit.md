# Upstream JUnit Test Differential Report (javac vs redeye)

- JDK: JDK 24 (`$HOME/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home`)
- Redeye binary: local copy of `$REDEYE_WORK/rd-l` at `$REDEYE_WORK/neon/junit/rd-l` (first 18 projects were run by the previous agent using `harness/run.py`; remaining 8 projects are run with `rd-l`).
- Commands run for XML comparison of the 18 completed projects: parsed every `TEST-*.xml` in `results/<project>/xml_javac` and `results/<project>/xml_redeye`, matching each `<testcase>` by `classname#name` (with occurrence index for duplicates) and comparing outcome (`passed`, `failed`, `error`, `skipped`, `missing`) and failure exception type.

## Summary Table

| Project | Files (native / javac / total) | javac tests (run / pass / fail / skip) | redeye tests (run / pass / fail / skip) | Difference |
|---|---:|---:|---:|---|
| FastCSV | 105 / 2 / 107 | 934 / 934 / 0 / 0 | 934 / 934 / 0 / 0 | None (0 diffs in 934 XML cases) |
| JSON-java | 87 / 0 / 87 | 839 / 839 / 0 / 6 | 839 / 839 / 0 / 6 | None (0 diffs in 845 XML cases) |
| commonmark-java | 181 / 0 / 181 | 2314 / 2314 / 0 / 1 | 2314 / 2314 / 0 / 1 | None (0 diffs in 2315 XML cases) |
| commons-cli | 90 / 0 / 90 | 1515 / 1515 / 0 / 61 | 1515 / 1515 / 0 / 61 | None (0 diffs in 1576 XML cases) |
| commons-codec | 189 / 3 / 192 | 23267 / 23242 / 1 / 1 | 23267 / 23242 / 1 / 1 | None (0 diffs in 23269 XML cases; 1 same-fail, 24 aborted in both) |
| commons-text | 217 / 3 / 220 | 2042 / 2035 / 4 / 1 | 2042 / 2035 / 4 / 1 | None (0 diffs in 2043 XML cases; 4 same-fail, 3 aborted in both) |
| commons-validator | 164 / 0 / 164 | 3450 / 3450 / 0 / 3 | 3450 / 3450 / 0 / 3 | None (0 diffs in 3453 XML cases) |
| gson | 202 / 11 / 213 | 4745 / 4739 / 1 / 18 | 4745 / 4739 / 1 / 18 | None (0 diffs in 4763 XML cases; 1 same-fail, 5 aborted in both) |
| jackson-annotations | 63 / 0 / 63 | 84 / 84 / 0 / 0 | 84 / 84 / 0 / 0 | None (0 diffs in 84 XML cases) |
| jackson-core | 414 / 2 / 416 | 1450 / 1450 / 0 / 2 | 1450 / 1450 / 0 / 2 | None (0 diffs in 1452 XML cases) |
| javapoet | 39 / 0 / 39 | 388 / 386 / 2 / 1 | 388 / 386 / 2 / 1 | None (0 diffs in 389 XML cases; 2 same-fail) |
| jimfs | 113 / 0 / 113 | 6365 / 6356 / 9 / 1 | 6365 / 6356 / 9 / 1 | None (0 diffs in 6366 XML cases; 9 same-fail) |
| joda-time | 326 / 0 / 326 | 12782 / 12781 / 1 / 0 | 12782 / 12781 / 1 / 0 | None (0 diffs in 12782 XML cases; 1 same-fail) |
| jooq-joor | 23 / 0 / 23 | 61 / 58 / 1 / 1 | 61 / 58 / 1 / 1 | None (0 diffs in 62 XML cases; 1 same-fail, 2 aborted in both) |
| jsoup | 207 / 1 / 208 | 2529 / 2529 / 0 / 0 | 2529 / 2529 / 0 / 0 | None (0 diffs in 2529 XML cases) |
| junit4 | 469 / 2 / 471 | 4639 / 4498 / 116 / 16 | 4639 / 4498 / 116 / 16 | None (0 diffs in 4655 XML cases; 116 same-fail + 3 container-fail + 25 aborted in both) |
| re2j | 43 / 1 / 44 | 1947 / 1947 / 0 / 0 | 1947 / 1947 / 0 / 0 | None (0 diffs in 1947 XML cases) |
| snakeyaml | 653 / 3 / 656 | 1159 / 1154 / 2 / 1 | 1159 / 1154 / 2 / 1 | None (0 diffs in 1160 XML cases; 2 same-fail, 3 aborted in both) |
| commons-csv | 62 / 1 / 63 | 1757 / 1757 / 0 / 11 | 1757 / 1757 / 0 / 11 | None (0 diffs in 1768 XML cases; from existing `xml_javac`/`xml_redeye`) |
| commons-io | 583 / 12 / 595 | timed out at 420s | 8610 / 8602 / 0 / 34 | redeye: 0 failures (8,602 passed, 34 skipped, 8 aborted); javac JUnit timed out at 420s (1 file `PathUtilsContentEqualsTest.java` excluded for JDK 13+ overload ambiguity under `--release 17`) |
| commons-lang | 259 / 407 / 666 (prev) | not finished | not finished | Fixed in `projects.py` (JUnit 6.1.3 for repeatable `@ValueSource` and `JRE.JAVA_23`); not run before 60m session limit |
| commons-pool | — | not finished | not finished | Not run before 60m session limit (heavy `slot` contention) |
| commons-collections | — | not finished | not finished | Not run before 60m session limit (heavy `slot` contention) |
| roaringbitmap | — | not finished | not finished | Not run before 60m session limit (heavy `slot` contention) |
| vavr | 0 / 0 / 96 (prev crash) | compile fail (`-proc:none`) | crash (prev `redeye`) | `javac` test compile fails under `-proc:none` (needs `vavr-match` annotation processor for `Patterns` / `MatchTest_DeveloperPatterns`); previous `redeye` trapped on `main` (`findings/StaticIntersectionCastLambda.java`); not re-tested with `rd-l` before 60m limit |
| guava | 878 / 649 / 1527 (prev) | not finished | not finished | Fixed in `projects.py` (`MacHashFunctionTest.java` excluded, `release=24` for `java.lang.classfile`); not run before 60m session limit |

## Part 1: 18 Completed Projects (Test-by-Test XML Comparison)

All 18 projects with existing `xml_javac` and `xml_redeye` reports were compared test-by-test across **70,595** XML `<testcase>` entries:
- Every single test present in `xml_javac` is present in `xml_redeye`, and vice versa.
- Every single test has the exact same outcome (`passed`, `failed`, `error`, `skipped`) and exception type under both compilers.
- Container failures (`junit4`: 3 containers failed in both) and aborted tests match identically.
- **0 redeye-only failures, 0 javac-only failures, 0 missing tests.**

## Part 2: Remaining 8 Projects

### commons-csv
- Already compiled and executed under both `javac` and `redeye` by the previous run (62 native / 1 javac / 63 total files). `summary.json` had `null` counts only because a test redirected `System.out`, hiding JUnit ConsoleLauncher's summary block before the XML-fallback parser was added to `runner.py`.
- Direct XML comparison of `results/commons-csv/xml_javac` vs `results/commons-csv/xml_redeye`: **1,768** test cases each (`1,757 passed, 0 failed, 0 errors, 11 skipped`), **0 differences**.

### commons-io
- Excluded `src/test/java/org/apache/commons/io/file/PathUtilsContentEqualsTest.java` in `harness/projects.py` (not a redeye issue: `FileSystems.newFileSystem(Path, null)` is ambiguous under `--release 17` due to JDK 13 adding `newFileSystem(Path, Map<String, ?>)`).
- Run via `slot python3 -u harness/run.py commons-io` using local `rd-l` (waited ~20m in `slot` queue, ran ~15m):
  - `javac` compile: `main` 278 files ok (17.0s), `test` 317 files ok (45.2s).
  - `javac` JUnit: timed out at 420.07s (`timeout_sec=420`), so no `xml_javac` report was written.
  - `rd-l` compile: `main` 278 files ok (4.8s, `tier=Hottest+Normal native=275 javac=3`), `test` 317 files ok (16.3s, `tier=Hottest+Normal native=308 javac=9`). Total: **583 native / 12 javac / 595 files**.
  - `rd-l` JUnit: completed in 390.5s (`rc=0`): **8,644 tests found, 8,602 passed, 0 failed, 34 skipped, 8 aborted, 0 container failures**.
- Because `rd-l` had **0 failures** across all 8,644 tests, there are no redeye-only failures in `commons-io`; however, `javac` JUnit needs a higher `timeout_sec` (e.g. 600s) to produce `xml_javac` for a 1-to-1 XML diff.

### Not Finished Within 60-Minute Session Limit (due to ~20m/slot contention)
- **commons-lang**: Previous run failed `test` compile under both compilers because `DiffResultTest.java` uses repeatable `@ValueSource` and `TypeUtilsTest.java` uses `JRE.JAVA_23`, both requiring JUnit 6. Updated `harness/projects.py` to use `junit-platform-console-standalone:6.1.3`; not yet executed.
- **commons-pool**, **commons-collections**, **roaringbitmap**: Not yet executed due to 60-minute session limit (~20m wait per `slot` acquisition on the shared machine).
- **vavr**: Previous run had `javac` fail on `test` because `-proc:none` disables `vavr-match` annotation processing (`Patterns`, `MatchTest_DeveloperPatterns`), and previous `redeye` trapped on `main` (`bounds_check` in `langserve.Index.sym`, minimized in `findings/StaticIntersectionCastLambda.java`). Not re-tested with `rd-l` before session limit.
- **guava**: `harness/projects.py` already has `MacHashFunctionTest.java` excluded and `release=24` for `test` (`java.lang.classfile`); not yet executed before session limit.

## Part 3: Redeye-Only Failures
- **0 redeye-only test failures** were observed across the 18 completed projects (70,595 XML test cases), `commons-csv` (1,768 XML test cases), and `commons-io` under `rd-l` (8,644 tests, 0 failures).
- The only pre-existing redeye bug in `findings/` is `findings/StaticIntersectionCastLambda.java` (compile-time trap on `vavr` `main` from the previous `redeye` binary; not re-verified with `rd-l` due to time).
