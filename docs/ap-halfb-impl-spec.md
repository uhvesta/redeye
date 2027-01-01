# Annotation Processor Two-Phase Execution Implementation Spec (Half B, REDEYE §3B.2)

Spec date: 2027-01-01. Base branch: `work/merge` (`c483b53`).
Prerequisite: Wave 2/3 reconciliation from `docs/processors-3b2-plan.md` §5 steps 1–4 (`ba5d46a`, `cf18a5a`, `e04e9e6`, `31261b4`, `a05805d`, plus Half A audit fixes F3/F5/F6).

## 1. Goal & Scope

Half A (processor gating) is already implemented on `fix/3b2-ap-gating-tests` (`ba5d46a`). Half B implements the second half of REDEYE §3B.2: when gating cannot skip annotation processors, run **only** the annotation-processing phase (`-proc:only`) in the warm helper JVM via `OP_RUN_AP`, return generated `.java` sources (`GeneratedSource`) plus diagnostics, and compile `original + generated` sources natively afterward.

**Non-goals for these 3 PRs:**
- Interactive AST handle RPCs (`OP_GET_ELEMENTS`, `OP_GET_ENCLOSED`, `OP_GET_TYPE`, `HandleEntry`, `MmapBridge` in `ap/shm.blood`). Half B uses standard public `javax.annotation.processing` and `javax.tools` APIs inside `RedeyeHelper` so real processors execute unmodified.
- Native emission of processor-generated `.class` files or non-`.java` resources (`CLASS_OUTPUT` / non-`.java` `SOURCE_OUTPUT`). Any run that creates them falls back cleanly to the full JDK compiler.
- Caching `ApRunResult` across builds (processors may inspect files, timestamps, or resources outside `opts.sources`). Only Phase 2 native compilation is cached.
- Using any external compiler source implementation; rely strictly on public `javax.annotation.processing` / `javax.tools` specifications and existing repository code.

## 2. Existing Building Blocks (Reuse As-Is)

| File | Existing Symbol / Behavior |
|---|---|
| `ap/shm.blood` | `SHM_MAGIC`, `SHM_VERSION`, `OP_RUN_AP` (`1`), `GeneratedSource { path, content }`, `ApDiagnostic`, `ApResponse`, `encode_frame` / `decode_frame`, `encode_ap_response` / `decode_ap_response` |
| `ap/pool.blood` | `wyhash`, `processor_cp_key(jars)`, `helper_jvm_flags()`, `RECYCLE_MAX_REQS`, `RECYCLE_MAX_METASPACE_MB` |
| `ap/live.blood` | `ensure_helper_compiled`, `helper_port_file`, `start_warm_helper_daemon` (retains `jvm: Vec<str>` from `cf18a5a`), `send_frame_tcp`, `parse_jvm_dir_version` (`8b28385`), opcode/sequence-checked response decoder (`8b28385`), `combine_helper_output` (`a05805d`) |
| `ap/helper_java.blood` | FNV-1a `headerAndPayloadChecksum` (`8b28385`), `synchronized getOrCreateLoader` (`8b28385`), unified `resolveArgsForCwd` / `VALUES` / `resolveValue` / `resolveSystemValue` / `resolveModuleSpecPath` / `--processor-module-path`, **F8 invariant**: `mkdirs()` for `"-d"` only (never `"-s"`) |
| `cli/flags.blood` | `CompileOpts` (`source_out_dir`, `proc_mode`, `proc_full`, `processors`, `processor_path`, `extra_flags`, `output_dir`, `output_jar`, `ijar_path`, `jdeps_path`, `sources`), `takes_value` |
| `cli/router.blood` | `native_first(opts, tier)` (`opts.xplugins.len() == 0 && !(tier is .Normal)`) — `.Hotish` already enters `compile_request` |
| `cli/typed.blood` | `compile_request`, `compile_typed_request`, `compile_typed`, `TypedOutcome` (unified 3-tuple `.Classes(classes, headers, said)` per `docs/merge-plan.md`), `TypedKeep`, `Target { key, marks, ws, files, theirs, used, bytes }`, `Processing`, `processors_run`, `processing`, `harmless` |

## 3. Minimal Protocol & Data-Flow Design

### 3.1 `OP_RUN_AP` Wire Format

- **Request payload:** Reuse the existing live request encoding in `ap/live.blood` (`[cwd: len+utf8][argc: u32 BE]([arg: len+utf8])*`). Do not switch to `ApRequest` (its `handles` table is unused in Half B).
- **Response payload:** Leave `ApResponse` and its tests in `ap/ap_tests.blood` untouched. Add a minimal `ApRunResult` payload in `ap/shm.blood`:
  - `[exit_code: i32 BE]`
  - `[flags: u8]` — bit `0x01` = `has_non_source_outputs` (remaining bits reserved, must be `0` when encoded)
  - `[diagnostics: len+utf8]` — exact combined tool output from the AP round
  - `[gen_count: u32 BE]` followed by `gen_count` × `[path: len+utf8][content: len+utf8]`
- **Size & UTF-8 bounds:** Total `generated` payload capped at `32 MiB` (comfortably below the `64 MiB` frame limit). If any generated `.java` file fails UTF-8 decoding or the cap is exceeded, set `has_non_source_outputs = true` and return an empty `generated` list so the driver falls back cleanly.
- **No `--one-shot-ap` mode:** If the warm helper daemon cannot be reached, times out, or fails frame/payload decoding, `run_ap_via_helper_jvm` returns `.Err(reason)` and the driver falls back directly to the existing full-compile helper path.

### 3.2 End-to-End Sequence

1. `cli/main.blood` / `cli/worker_loop.blood` calls `compile_request(...)` when `native_first(opts, tier)` is true.
2. `compile_typed_request` runs existing option checks, `plugins_in`, and Half A `processing(...)`.
3. If `processing(...)` skips all processors or handles Lombok alone, stay on the existing Half A / Lombok path.
4. Otherwise, if `REDEYE_AP_HALFB=1` (until PR B3 promotes it to default) and `can_run_ap_two_phase(...)` passes, call `redeye.ap.run_ap_via_helper_jvm(java_home, ap_args, cwd)`.
5. `RedeyeHelper` handles `OP_RUN_AP` with `-proc:only` and fresh temp dirs for `StandardLocation.SOURCE_OUTPUT` and `StandardLocation.CLASS_OUTPUT`, collects generated `.java` files + `has_non_source_outputs` + `exit_code` + `diagnostics`, deletes its temp dirs in `finally`, and replies with `encodeApRunResponse`.
6. Driver falls back to full compile if `run_ap_via_helper_jvm` returns `.Err`, `exit_code != 0`, `has_non_source_outputs == true`, or any generated path fails validation.
7. Driver stages `generated` into a fresh temp dir, appends them to `at: Vec<SourceAt>` (with content digests), and runs `compile_typed(...)` with an AP-aware `facts` suffix.
8. On `.Classes` / `.Joined`: if `-s` is set, write `generated` to `-s`; delete temp staging dir; return `ap_diag + native_said`. On `.Partly` or `.Refused`: delete temp staging dir without touching `-s` and fall back to full compile.

## 4. The Three Implementation PRs

### PR B1 — Helper Protocol, `OP_RUN_AP` Handler, and Client Wrapper

**Files:** `ap/shm.blood`, `ap/helper_java.blood`, `ap/live.blood`, `ap/ap_tests.blood`

1. **`ap/shm.blood`**
   - Add:
     ```blood
     pub const AP_FLAG_NON_SOURCE_OUTPUT: u8 = 1

     pub struct ApRunResult {
         pub exit_code: i32,
         pub has_non_source_outputs: bool,
         pub diagnostics: str,
         pub generated: Vec<GeneratedSource>,
     }

     pub fn encode_ap_run_response(resp: ApRunResult) -> Vec<u8>
     pub fn decode_ap_run_response(bytes: [u8]) -> Result<ApRunResult, str>
     ```
   - `decode_ap_run_response` must validate `bytes.len() >= 9`, read `exit_code` (i32 BE), `flags` (`(flags & AP_FLAG_NON_SOURCE_OUTPUT) != 0`), `diagnostics`, `gen_count`, and each `(path, content)` pair using `read_str` (UTF-8 + bounds checked).

2. **`ap/helper_java.blood`**
   - Stop aliasing `OP_RUN_AP` to the full-compile payload handler in both `runServer(...)` (line 319 on `work/merge`, line 395 on `31261b4`) and `runLoop(...)` (line 366 on `work/merge`, line 446 on `31261b4`). Route `OP_RUN_AP` to `handleApPayload(payload)`.
   - Keep `headerAndPayloadChecksum(...)` verification, `synchronized getOrCreateLoader(...)`, unified JDK 8–25 option resolution, and **F8** (`"-d".equals(a)` only in `mkdirs()`).
   - Add `private synchronized byte[] runApOnlyPayload(String cwd, List<String> args) throws IOException`:
     - Obtain the system compiler instance via `javax.tools.ToolProvider`; if `null`, return `exit_code = 2` with diagnostic message.
     - Resolve `args` via `resolveArgsForCwd(cwd, args)`.
     - Bail cleanly (`exit_code = 2` or `has_non_source_outputs = true`) if an unexpanded `@argfile` remains, `-proc:none` is present, or `-s` names a missing or non-directory path (preserving F8). If `-s` points to a non-empty directory, set `has_non_source_outputs = true` so the driver falls back (avoids guessing whether a processor reads pre-existing files in `-s`).
     - Strip `-d <dir>`, `-s <dir>`, `-h <dir>`, and `-proc:full`; force `-proc:only`. Partition remaining tokens into compiler options and positional `.java` source files (respecting `takesValueOpt` / path options).
     - Create temp dirs `apGenDir = Files.createTempDirectory("redeye-ap-gen-")` and `apOutDir = Files.createTempDirectory("redeye-ap-out-")`.
     - Obtain `StandardJavaFileManager fm = compiler.getStandardFileManager(null, null, StandardCharsets.UTF_8)`. Bind `StandardLocation.SOURCE_OUTPUT` to `apGenDir` and `StandardLocation.CLASS_OUTPUT` to `apOutDir` via `fm.setLocation(...)`. Load source files with `fm.getJavaFileObjectsFromFiles(sourceFiles)`.
     - Run `compiler.getTask(diagWriter, fm, null, apOpts, null, units).call()`. Map `Boolean.TRUE` to `exit_code = 0`, `Boolean.FALSE` to `1`, and `IllegalArgumentException` / `RuntimeException` to `2` with exception message appended to `diagWriter`.
     - Close `fm` before walking outputs.
     - Walk `apOutDir`: if any regular file exists, set `hasNonSource = true`.
     - Walk `apGenDir` (sorted by normalized forward-slash relative path, rejecting leading `./` or `..` segments):
       - Any non-`.java` regular file -> `hasNonSource = true`.
       - Each `.java` file -> read bytes; accumulate size against `32 * 1024 * 1024`; decode strictly with `StandardCharsets.UTF_8.newDecoder()` (`CodingErrorAction.REPORT`). On overflow or `CharacterCodingException`, set `hasNonSource = true`, clear list, stop collecting.
     - Always delete `apGenDir` and `apOutDir` recursively in `finally`.
     - Increment `handledRequests++` so `shouldRecycle()` still bounds metaspace.
     - Encode response via `encodeApRunResponse(...)` matching `ap/shm.blood` bit-for-bit.
   - Note: `URLClassLoader` pool stays keyed/cleared via `OP_CLEAR_CP`; do not cache `StandardJavaFileManager` or output dirs across requests.

3. **`ap/live.blood`**
   - Add pure `pub fn decode_matching_ap_response(resp_frame: ShmFrame, expected_seq: u32) -> Result<ApRunResult, str>` verifying `resp_frame.opcode == OP_RUN_AP` and `resp_frame.seq == expected_seq` (mirroring the decoder added in `8b28385`).
   - Add `pub fn run_ap_via_helper_jvm(java_home: str, args: Vec<str>, cwd: str) -> Result<ApRunResult, str> needs { std.sys.Host }`:
     - Honor the test-disable env guard used by the existing helper client entry point (return `.Err("helper jvm is off")`).
     - Call `ensure_helper_compiled(java_home)?`.
     - Encode payload with the existing live request encoder.
     - Try existing warm daemon via `helper_port_file(...)` (seq `4`), then `start_warm_helper_daemon(...)` (seq `5`, preserving `jvm: Vec<str>` from `cf18a5a`).
     - Validate reply with `decode_matching_ap_response`. On any I/O, timeout, opcode/seq, or decode error, return `.Err(msg)`.
     - Leave `combine_helper_output` (`a05805d`) intact on the existing one-shot helper path.

4. **Pure Unit Tests (`ap/ap_tests.blood`)**
   - `ApRunResult` round-trip (empty, multiple `GeneratedSource` entries, `has_non_source_outputs` both values, non-zero `exit_code`, multi-byte UTF-8).
   - `decode_ap_run_response` rejects empty, truncated header/strings, and invalid UTF-8.
   - `decode_matching_ap_response` rejects mismatched opcode and mismatched `seq`.
   - Embedded `RedeyeHelper.java` checks: `OP_RUN_AP` dispatches to `handleApPayload` (not the full-compile handler), uses `StandardLocation.SOURCE_OUTPUT` / `StandardLocation.CLASS_OUTPUT`, forces `-proc:only`, does not call `mkdirs()` for `"-s"`, and includes `encodeApRunResponse` + `CodingErrorAction.REPORT`.

### PR B2 — Two-Phase Driver, `-s` Handling, and Cache-Key Integration

**Files:** `cli/typed.blood`, `cli/main.blood`, `cli/worker_loop.blood`, `cli/processors_tests.blood` (or new `cli/ap_halfb_tests.blood`)

1. **Pure Helpers (`cli/typed.blood`)**
   - `is_ap_option(a: str) -> bool`: true for `-A` options (`a.starts_with("-A") && a.len() > 2`). Keep `-A*` rejected in non-AP `harmless()` so pure non-AP compiles are unchanged.
   - `can_run_ap_two_phase(opts: CompileOpts, jdk_version: u16, found: Processing) -> Option<str>`: returns `.None` only when all hold:
     - `processors_run(opts, jdk_version)` and `found.why != ""` and `!found.lombok` (no Lombok + non-Lombok mixed run in B2).
     - `opts.proc_mode` is `.Full` (not `.None`, not `.Only`).
     - `opts.xplugins.len() == 0`, `opts.module_path.len() == 0`, `!opts.werror`.
     - All `opts.xlint` entries are `"none"` or start with `"-"`.
     - Every flag in the filtered extra-flags list from `cli/typed.blood` (`typed_options_refused`, line 136 on `ba5d46a`) passes `harmless(flag, next)` or `is_ap_option(flag)`.
     - Version/release checks match `typed_options_refused` (`jdk_version >= 22u16` and `compared(source)` / `compared(release)`).
     - If `opts.source_out_dir is .Some(d)` and directory is missing (checked by caller), refuse immediately (F8).
     - JDK 21/22 implicit-processor guard (F6): keep existing refusal when `found_any && jdk_version < 23u16 && !opts.proc_full && opts.processors.len() == 0 && opts.processor_path.len() == 0`.
   - `validate_generated_sources(generated: Vec<GeneratedSource>, orig_sources: Vec<str>) -> Result<(), str>`: reject empty paths, absolute paths, `\` separators, `.` / `..` segments, non-`.java` extensions, duplicate generated paths, or collisions with `orig_sources`.
   - `ap_cache_key_suffix(opts: CompileOpts, proc_cp_key: u64, proc_cp_complete: bool, gen_digest: u64) -> str`:
     - Deterministically encodes `opts.proc_mode`, `opts.proc_full`, `opts.source_out_dir`, `opts.processors`, `opts.processor_path`, `proc_cp_key`, `-A*` flags (already in `extra_flags` — still included for explicitness), and `gen_digest`.
     - `gen_digest`: `wyhash` over sorted `(g.path, wyhash(g.content))` pairs.
     - `proc_cp_key`: reuse `redeye.ap.processor_cp_key(jars)` over `opts.processor_path` (or `opts.classpath` when `processor_path` is empty), hashing each entry from Bazel `digests` when present, or file contents on disk (set `proc_cp_complete = false` if any entry is a directory or unreadable).

2. **Two-Phase Driver (`cli/typed.blood`)**
   - Extend `compile_request(...)` (which already returns `Compiled`):
     - Feature gate: only attempt Half B when `(std.sys.Env.var("REDEYE_AP_HALFB") ?? "") == "1"` (until PR B3 enables by default).
     - Build AP args using the existing helper argument builder in `cli/main.blood` (forwarding `-cp`, `-processorpath`, `--processor-module-path`, `-processor`, `-A*`, `--release`/`-source`/`-target`, `-encoding`, `-Xmaxerrs`/`-Xmaxwarns`, `-implicit:*`, and `opts.sources`). Note: omit `-d` or pass a harmless dummy dir since `RedeyeHelper` overrides `-d`/`-s` to its temp dirs.
     - Call `redeye.ap.run_ap_via_helper_jvm(java_home, ap_args, cwd)`.
     - Fall back (return `.Refused(why)`) on `.Err(why)`, `res.exit_code != 0`, `res.has_non_source_outputs`, or `validate_generated_sources(...)` failure.
     - Note on diagnostics: do **not** fall back on `res.diagnostics` when `res.exit_code == 0` (notes and warnings from `Messager` are normal). Retain `res.diagnostics` verbatim.
     - Stage `res.generated` under `$TMPDIR/redeye-ap-${pid}-${tag}/gen/<rel_path>`.
     - Build `combined_at`: original `SourceAt` entries + generated `SourceAt { name: g.path, path: staged_path, digest: blake3(g.content), headers }`.
     - Compute `proc_cp_key` and `gen_digest`; append `ap_cache_key_suffix(...)` to `facts`.
     - Run `compile_typed(mut keep, typed_label(opts), facts, java_home, jdk_text, build, combined_at, cp, Expand { lombok: false, claims: [], quiet: opts.nowarn, cwd })`.
     - Note on caching soundness: if `!proc_cp_complete`, remove any existing `Target` for `label` before/after compiling (mirrors `has_empty` for classpath dirs) so warm workers never reuse stale outputs across directory-based processor paths.
     - On `.Classes(classes, ...)` / `.Joined(classes, n, native_said)`:
       - If `opts.source_out_dir is .Some(sdir)`: write `res.generated` to `at_dir(dir, sdir)`.
       - Delete staging dir.
       - Concatenate `res.diagnostics` + `native_said` into `said` and return `.Done(classes, n, said)`.
     - On `.Partly(...)` or `.Refused(why)`: delete staging dir without touching `-s`, and return `.Refused(...)` so the caller executes a clean full compile.

3. **`cli/main.blood` & `cli/worker_loop.blood` Integration**
   - Verify both call sites forward `said` unchanged on `.Done(...)` (`cli/main.blood:558`, `cli/worker_loop.blood:900`).
   - Verify `worker/target_cache.blood` (`TargetCache`) is **not** populated on two-phase AP builds (current `worker_loop.blood` routes `native_first` builds exclusively through `TypedKeep`). If a future change commits two-phase outputs into `TargetCache`, it must fold `ap_cache_key_suffix` into the cache key.
   - Verify `--verbose` prints `[redeye] tier=Hottest+AP ...` (or similar concise reason on fallback) without altering non-verbose stdout/stderr.

4. **Pure Unit Tests (PR B2)**
   - `ap_cache_key_suffix`: invalidates on changed processor JAR hash, added/removed processor JAR, changed `-processor` name, changed `-Akey=val`, changed `-s` path, changed generated path or content; stable on identical inputs.
   - `validate_generated_sources`: accepts clean relative `.java` paths; rejects empty, absolute, `..`, `.`, backslash, non-`.java`, duplicate, and original-source-colliding paths.
   - `is_ap_option`: accepts `-Afoo`, `-Afoo=bar`; rejects `-A` (len 2), `-Bfoo`, `--add-exports`.
   - `can_run_ap_two_phase`: rejects `-proc:none`, `-proc:only`, `-Werror`, `-Xplugin:*`, `--module-path`, `-Xlint:all`, mixed Lombok+AP, non-`compared` release.

### PR B3 — Real-Processor Parity Validation & Default Rollout

**Files:** parity harness tests under `tools/` (or existing corpus runner), `docs/` parity record, default-flag flip in `cli/typed.blood`

- Run byte-for-byte class equality, `-s` generated-source equality, exit code, and `diagnostics` parity against the full JDK compiler on:
  1. `log4j-core-2.17.1` (`PluginProcessor`) — emits `CLASS_OUTPUT` resource; verifies clean fallback via `has_non_source_outputs`.
  2. AutoValue — pure `.java` source generation.
  3. Dagger — multi-round source generation + `-A` flags + `Messager` notes/warnings.
  4. Vavr / Immutables — source generation + generic-heavy signatures + error fallback.
  5. Synthetic fixtures: missing `-s` (F8 error parity), non-empty `-s` (fallback), AP non-zero exit (diagnostic parity), AP `createClassFile` / `createResource` (`has_non_source_outputs`), AP `Kind.NOTE` / `Kind.WARNING` with exit 0 (preserved in `said`), warm worker rebuild after modifying processor JAR / `-A` option / annotated source.
- Record Phase 1 AP-only time, Phase 2 native time, and fallback counts by reason (`has_non_source_outputs`, `exit_code != 0`, `partly`, `daemon_err`, `non_empty_s`, `unsupported_flag`).
- Remove/invert `REDEYE_AP_HALFB=1` gate to default-on only after all pure source-generating targets match byte-for-byte with 0 regressions.

## 5. Summary & Verification Order

| PR | Scope | Key Files | Gate to Proceed |
|---|---|---|---|
| **B1** | `ApRunResult` codec, `OP_RUN_AP` `-proc:only` handler, `run_ap_via_helper_jvm` | `ap/shm.blood`, `ap/helper_java.blood`, `ap/live.blood`, `ap/ap_tests.blood` | `ap/ap_tests.blood`, `ap/ap_gating_tests.blood`, `ap/ap_bugs_fix_tests.blood`, `ap/helper_opts_fix_tests.blood` pass |
| **B2** | Two-phase driver, `-s` staging, `facts`/`Target.key` cache invalidation, `REDEYE_AP_HALFB=1` gate | `cli/typed.blood`, `cli/main.blood`, `cli/worker_loop.blood`, `cli/processors_tests.blood` | Pure B2 tests + existing `cli/processors_tests.blood` and `cli/ap_gating_edge_tests.blood` pass; 0 regressions with flag off |
| **B3** | Real-processor parity matrix, perf/fallback telemetry, default-on flip | `tools/`, `docs/`, `cli/typed.blood` | Byte-for-byte class & diagnostic parity across pure source-generating matrix; clean fallback on `log4j-core-2.17.1` and non-source outputs |
