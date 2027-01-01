# `javac 24` Flag & `@argfile` Parity Audit (Maven/Gradle)

Black-box audit of `cli/flags.blood`, `cli/command_line.blood`, `cli/launch.blood`, and `cli/paths.blood` against `javac 24` (`javac --help`, `javac --help-extra`, `javac --help-lint`, and black-box CLI invocations).

## Summary of Fixes Made in `cli/flags.blood`

1. **`parse_flags` fault precedence (`cli/flags.blood`)**: Guarded the deferred `--release` validation with `opts.fault == ""` so an earlier parse error (e.g., `--release 08 -proc:foo`) is not overwritten. Verified against `javac 24`, which reports `error: invalid flag: -proc:foo` (exit 2) for both `--release 08 -proc:foo` and `--release 99 -proc:foo`.
2. **`tokenize_argfile` edge cases (`cli/flags.blood`)**:
   - Treated form-feed (`0x0c`) as whitespace outside quotes.
   - Unescaped `\f` to `0x0c` inside quotes.
   - Terminated `#` comments on `\r` as well as `\n`.
   - Skipped leading whitespace after backslash line continuations (`\n`, `\r\n`, `\r`) inside quotes.

## Flag Parity Matrix

| Flag | Status | Behavior & Remaining Gaps vs. `javac 24` |
|---|---|---|
| `-version` / `--version` | Supported | Mapped to `StepKind.Show("--version")`, deduplicated, redirected by `-Xstdout`. Distinct from `--redeye-version`. |
| `-fullversion` / `--full-version` | **Gap (fallback)** | Not listed in `javac_options()` (`cli/command_line.blood`), so `parse_command` marks `unsure` and delegates to `javac`. `javac 24` prints `javac full version "<ver>"` to stdout (or `-Xstdout`), exit 0; rejects `-fullversion=1` / `--full-version=1` (exit 2). |
| `-J-Xmx512m` | Supported (launcher) | `launch()` strips `-J*` into `opts.jvm`. `jvm_option_is_idle("-Xmx512m")` is `true` (exact lower bound `>= 512m`); forwarded to helper JVM when `.packs()` is true. Direct `parse_command` without `launch()` marks `unsure`. Inside `@argfile`, `javac 24` rejects `-J-Xmx512m` with `invalid flag`. |
| `-J-Dfoo=bar` | Fallback | `jvm_option_is_idle("-Dfoo=bar")` is `false`, so `launch()` delegates to `javac` (or forwards to helper JVM if `.packs()` is true). |
| `--patch-module` | Parsed / **Native gap** | `takes_value`, duplicate module check, and empty-value check (`a=`) match `javac 24`. Sets `opaque = true`; `paths_refused()` delegates to `javac`/helper. |
| `--system` | Partial | `takes_value` and `--release` conflict match `javac 24`. Native path supports `--system <jdk>` when `release` is unset, `source >= 9`, and value != `"none"`. `--system none` and `source < 9` delegate to `javac` (in `javac 24`: `--system none` fails exit 1; `--system missing` fails exit 2). |
| `--source-path` / `-sourcepath` | Supported | `takes_value`, `path_opts()`, and native `paths_refused()` allowed. `--source-path=...` accepted; `-sourcepath=...` rejected. |
| `-h` | Supported | `takes_value`, `path_opts()`, native `paths_refused()` allowed, and `late_faults()` rejects regular files (`not a directory: <path>`, exit 2). `-h=...` rejected. |
| `-s` | Supported | Stored in `CompileOpts.source_out_dir`; `late_faults()` rejects regular files. `-s=...` rejected. |
| `-d` | Supported | Stored in `CompileOpts.output_dir` (empty `""` maps to `"."`); `late_faults()` rejects regular files. `-d=...` rejected. |
| `-encoding` | Partial | `takes_value`; `-encoding=...` rejected. Single-byte/UTF-8/UTF-16 handled natively; other charsets (e.g., `GBK`) fall back to `javac`. |
| `-parameters` | Supported | Sets `opts.parameters = true`; `=value` / `:value` rejected. |
| `-g` | Supported | Sets `DebugInfo.All` only if currently `.Default` (does not override `-g:none` or `-g:...`). |
| `-g:none` | Supported | Sets `DebugInfo.None` if no custom keys were previously set; mixing with keys in the same flag rejected. |
| `-g:lines,vars,source` | Partial | Order-independent, accumulates across flags, accepts trailing/empty commas (`-g:lines,`, `-g:lines,,vars`), rejects uppercase (`-g:LINES`). **Gap**: `javac 24` accepts `-g:,` and `-g:,,,`, whereas `command_line.blood` returns `.Unknown` (`unsure`). |
| `-target` / `--target` | Supported | Parsed by `level()`. `--target=...` accepted; `-target=...` rejected. Leading zero (`08`) rejected; `1.10` accepted as 10; `1.11` and `< 8` delegate to `javac`. |
| `-source` / `--source` | Supported | Parsed by `level()`. `--source=...` accepted; `-source=...` rejected. `options_said()` covers `target < source`, obsolete `8`, and missing system-modules/bootclasspath warnings. |
| `--release` | Supported | Parsed by `release_of()`; last `--release` wins; conflicts with `--source`/`--target`/`--system`/bootclasspath checked. Earlier fault precedence fixed in `cli/flags.blood`. |
| `-proc:none` | Supported | Sets `ProcMode.None`, `proc_given = false`. |
| `-proc:only` | Supported | Sets `ProcMode.Only`, `proc_given = true`. |
| `-proc:full` | Supported | Sets `ProcMode.Full`, `proc_given = true`, `StepKind.Since(21, a)`. |
| `-implicit:none` | Supported | Sets `ImplicitMode.None`, `PathOpts.implicit = false`; preserved by `build_javac_args_for_helper`. |
| `-implicit:class` | Supported | Sets `ImplicitMode.Class`, `PathOpts.implicit = true`; preserved by `build_javac_args_for_helper`. |
| `-Akey=val` | Partial | Validates dotted keys; rejects `-A`, `-A1`, `-A=x`. **Gap**: `javac 24` accepts `-Akey=`, `-Akey==val`, and `-Akey=a b` (exit 0), whereas `command_line.blood` sets `unsure` and delegates to `javac`. |
| `-Xlint:...` | **Gap (keys & diags)** | Empty `-Xlint:` rejected. `LINT_KEYS` in `cli/command_line.blood` is missing 6 keys present in `javac 24 --help-lint`: `dangling-doc-comments`, `incubating`, `lossy-conversions`, `output-file-clash`, `this-escape`, and `restricted` (each sets `unsure` and falls back). General lint warning emission awaits the langserve update noted in commit `d7a8ce9`. (Note: `-Xlint:-options -Xlint:options` suppresses the options warning in both `options_lint()` and `javac 24`.) |
| `-Xmaxerrs` | Supported (passthrough) | `takes_value`; accepts `0`, `-1`, and non-numeric strings (matching `javac 24`, exit 0). No native error count capping. |
| `-Xmaxwarns` | Supported (passthrough) | Same as `-Xmaxerrs`. |
| `-Xstdout` | Supported | `takes_value`; emits `StepKind.Log(path)`, redirects stdout/errors in `launch.blood`, dropped by `part_flags()`. Directory target, empty path, or missing parent dir falls back to `javac`. |
| `--enable-preview` | Parsed / **Native gap** | `late_faults()` enforces presence of `-source`/`--release` matching JDK version. Native preview compilation is deferred. |
| `--add-exports` | Parsed / **Native gap** | `takes_value`, validates `<mod>/<pkg>=<other>`. `paths_refused()` delegates to `javac`/helper (module graph resolution deferred). |
| `--add-reads` | Parsed / **Native gap** | `takes_value`, validates `<mod>=<other>`. `paths_refused()` delegates to `javac`/helper. |
| `--add-opens` | Parsed / **Native gap** | `takes_value`, emits `warning: [options] --add-opens has no effect at compile time`, skips syntax validation (matching `javac 24`, which accepts `--add-opens bad` with that warning and exit 0). `paths_refused()` delegates to `javac`/helper. |
| `--add-modules` | Parsed / **Native gap** | `takes_value`, rejects empty value with `no value for --add-modules option`. `paths_refused()` delegates to `javac`/helper. |
| `--limit-modules` | Parsed / **Native gap** | `takes_value`. **Gap**: `javac 24` rejects `--limit-modules ""` with `error: no value for --limit-modules option`, whereas `path_opts()` in `cli/paths.blood` does not reject an empty value. `paths_refused()` delegates to `javac`/helper. |

## `@argfile` Parity Matrix

Redeye has two `@argfile` tokenizers:
- **`argfile_words` (`cli/command_line.blood`)** — used by `launch.blood` for `javac` CLI parity.
- **`tokenize_argfile` + `expand_argfiles_pure` (`cli/flags.blood`)** — used by Bazel worker mode and unit tests.

| Case | `javac 24` | `argfile_words` | `tokenize_argfile` / `expand_argfiles_pure` |
|---|---|---|---|
| Whitespace (` `, `\t`, `\r`, `\n`, `\r\n`, `\f`) | Separators (`\x0b` is not) | Matches | Matches (after `\f` fix) |
| `#` comments (outside quotes, start of token) | Ends at `\n` or `\r`; mid-token `#` literal | Matches | Matches (after `\r` fix) |
| Single/double quotes, adjacent segments, `""`/`''` | Supported; empty quotes yield `""` | Matches | Matches |
| Backslash escapes inside quotes (`\n`, `\r`, `\t`, `\f`, `\\`, `\"`, `\'`, other) | Unescaped | Matches | Matches (after `\f` fix) |
| Line continuation inside quotes (`\\\n`, `\\\r\n`, `\\\r`) | Skips break + following whitespace | Matches | Matches (after fix) |
| Trailing `\` at EOF inside quotes | Emits `U+FFFF` | Returns `.None` (falls back to `javac`) | Keeps literal `\` |
| Unclosed quote at `\n` / `\r` | Ends token at line break | Matches | Continues across line break (diverges) |
| Backslash outside quotes | Literal `\` | Matches | Acts as escape (intentional; covered by `cli/cli_tests.blood`) |
| Nested `@argfile` inside an `@argfile` | **Not expanded** (`error: invalid flag: @af2`) | Single-level in `launch.blood` (matches) | Recursive up to depth 16 with cycle error (intentional; covered by `cli/cli_tests.blood`) |
| `@file` as option value (e.g. `-cp @af2`) | Treated as literal value | Expanded if top-level arg starts with `@` (gap) | Expanded anywhere token starts with `@` (gap) |
| Bare `@` | `error: invalid flag: @` | Passed through | Passed through (not expanded) |
