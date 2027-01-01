# CLI, Linux Platform, and Diagnostic Audit (REMAINING §3F.1 & §3F.4)

Status of items checked on `work/merge` (`c483b53`), disjoint from commits `3e9bea3`, `616a08e`, and `8b28385`.

## 1. §3F.1 Items Already Resolved on `work/merge`

Both concrete code items requested for §3F.1 were already implemented in commit `d56b19b` (merged via `05db5ee`) before this branch was created, although `REMAINING.md` still lists them:

- **`ap/live.blood` `detect_java_home()` `/usr/lib/jvm/*` scan**: `find_linux_jvm_home()` (lines 327–345) scans `/usr/lib/jvm/*`, filters hidden entries and entries lacking `bin/javac`, checks `release`, and delegates to `select_best_jvm_candidate()` (preferring `has_release`, feature version 24, highest version, `default-java`, canonical non-`-1.` names, then lexicographically smallest path). Existing precedence is preserved: `JAVA_HOME` → `~/.local-jdks/*` → `/usr/libexec/java_home` → `/usr/lib/jvm/*` → `/usr`. (Arch-digit parsing in `parse_jvm_dir_version()` is fixed separately in `8b28385`.)
- **`-implicit:none` / `-implicit:class` forwarding**:
  - `cli/flags.blood`: `ImplicitMode` enum (`Default`, `None`, `Class`), parsed at lines 383–386 (last flag wins). Unknown `-implicit:*` values fall through to `extra_flags` and are refused by `typed_options_refused()` (verified by `cli/cli_tests.blood:291`).
  - `cli/main.blood`: `build_javac_args_for_helper()` (lines 376–380) forwards `-implicit:none` and `-implicit:class`, omitting both for `Default`.
  - `cli/typed.blood`: `harmless()` (line 88) allows `-implicit:none` and `-implicit:class`; `compile_typed_request()` (lines 576–581) records `imp` in the cache `facts` key.

## 2. §3F.4 Audit: Diagnostic Streams, Exit Codes, Limits, Ordering

### A. Fixed in This Branch (Clean & Disjoint)

1. **`ap/live.blood` `run_helper_one_shot()` dropping stdout when stderr is non-empty**:
   - Previously returned `output.stderr` if non-empty, silently discarding `output.stdout` (for example, annotation processor or plugin writes to `System.out` during `--one-shot` fallback).
   - Fixed by adding pure helper `combine_helper_output(stdout, stderr)` and using it in `run_helper_one_shot()`, matching daemon mode where both compiler streams are captured into `diagOut`.
2. **`cli/typed.blood` `harmless()` accepting malformed `-Xmaxerrs` / `-Xmaxwarns` values**:
   - Previously accepted any `.Some(_)` value for `-Xmaxerrs` / `-Xmaxwarns`, so invalid values such as `-Xmaxerrs abc`, `-Xmaxerrs -1`, or values overflowing signed 32-bit `int` could be accepted natively on error-free files instead of falling back to fail with exit code `2`.
   - Fixed by adding pure `is_valid_diag_limit(s)` (non-empty ASCII decimal digits in `0..=2147483647`) and gating `-Xmaxerrs` / `-Xmaxwarns` in `harmless()`.

### B. Gaps Requiring Coordination (Not Changed Here)

1. **Critical bug in `ap/helper_java.blood:139-145` (`takesValueOpt`) — deferred due to overlap with `8b28385`**:
   - `resolveArgsForCwd()` (lines 179–181) rewrites any argument not starting with `-` via `resolveSinglePath(base, a)` unless the preceding flag is listed in `isSinglePathOpt`, `isPathListOpt`, or `takesValueOpt`.
   - `takesValueOpt()` omits `-Xmaxerrs`, `-Xmaxwarns`, `-profile`, `--default-module-for-created-files`, `-m`, `--module`, and `--module-version`.
   - As a result, invoking `-Xmaxerrs 100` or `-Xmaxwarns 50` from any non-empty `cwd` rewrites `100` to `<cwd>/100` before `ToolProvider.getSystemJavaCompiler().run(...)` executes, causing an invalid-number failure.
   - Similarly, `-Xstdout`, `--system`, `--module-source-path`, and `--processor-module-path` are absent from `isSinglePathOpt` / `isPathListOpt`.
   - Commit `8b28385` modifies line 144 of `ap/helper_java.blood` to add `--add-opens`, `--patch-module`, and `--upgrade-module-path`; coordinate this fix directly after `8b28385` merges.
2. **Zero-argument invocation stream and exit code (`cli/main.blood:503-506`)**:
   - Currently writes `USAGE` to stdout (`say`) and exits `0`.
   - Public command-line behavior for the JDK compiler with no arguments prints usage to stderr and exits `2`. Left unchanged to avoid breaking any scripts/tests expecting exit `0`.
3. **Stream separation in `RedeyeHelper` daemon mode (`ap/helper_java.blood:262`)**:
   - `compiler.run(null, diagOut, diagOut, resolved)` merges stdout and stderr into a single byte stream, which `cli/main.blood:446` always writes to stderr.
   - Flags or processors that intentionally write to stdout (e.g., informational flags or `System.out` output) are emitted on stderr. Separating stdout and stderr requires a wire-format bump in `encode_javac_response` / `decode_javac_response` and `RedeyeHelper.encodeJavacResponse`.
4. **`-Xstdout <file>` interaction with `RedeyeHelper`**:
   - `cli/flags.blood:278` recognizes `-Xstdout` in `takes_value`, and `cli/typed.blood` refuses it to fallback. Verify on a live JDK whether `compiler.run(...)` honors `-Xstdout` inside the helper JVM and whether `<file>` needs explicit `isSinglePathOpt` handling.
5. **I/O / packing error exit codes (`cli/main.blood:465-494, 560-563`)**:
   - Helper exit codes in `1..255` are preserved verbatim at line 452 (`0` on success, `2` on flag/argfile/no-source errors).
   - File-write and jar/jdeps packing failures currently exit `1` rather than `3` (system error). Confirm caller expectations (CLI vs Bazel worker) before changing.
6. **Diagnostic ordering and wording (`cli/typed.blood:419-435, 526-532`)**:
   - Native checking does not print diagnostics directly; on any `D_ERROR` it records the lowest-index source file's first error as the refusal reason and delegates the entire target to the fallback compiler. Thus wording, ordering, and `-Xmaxerrs` / `-Xmaxwarns` truncation remain faithful to the fallback compiler until native diagnostic rendering is enabled.
   - Note: `fix/3f4-diag-notes` and `fix/3f4-diag-wording` cover structured sub-notes and wording audits separately.
