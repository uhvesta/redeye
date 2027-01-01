# 3D + 3F Combined Dry-Run Integration & Merge Notes

Status of dry-run branch `fix/3d-3f-combined-dryrun` (based on `fix/3d-combined` `523c2b2`).

> **Scope:** Pure-authoring integration check. No Blood/Java builds or tests were run (`blood`, `bb.sh`, `javac`, `redeye`).

## 1. Branch & Merge Status

### Merged cleanly into `fix/3d-3f-combined-dryrun` (zero conflicts)

| Branch | Commit | Merge commit | Summary |
| --- | --- | --- | --- |
| `fix/3b2-ap-halfb-core` | `83ab4d3` | `2f22219` | Adds `ap/ap_halfb_core.blood` and `ap/ap_halfb_core_tests.blood` (disjoint pure `redeye.ap` module). |
| `fix/3b2-ap-halfb-java-handler` | `8ca8e9b` | `dbac226` | Adds `ap/helper/ApHalfBHandler.java`, `ap/helper/ApHalfBHandlerTest.java`, `tools/verify_ap_halfb_java_handler.py`, and 2 parity cases. |
| `fix/3e-parity-all-combined` | `b4c3d48` | `28eded4` | Adds 114 parity case files; the 2 files shared with `8ca8e9b` (`UnboxedCondCallChainLines.java`, `PolyCallDescriptorKey.java`) are byte-for-byte identical. |

### Inspected (not merged) via `git merge-tree --write-tree`

| Branch | Commit | Git merge-tree vs `HEAD` (`28eded4`) | Notes |
| --- | --- | --- | --- |
| `fix/3f-combined` | `195b0f3` | Auto-merges cleanly (auto-merges `cli/typed.blood`) | Includes `a05805d`, `31261b4`, `b814fe3`, `e19e738`, and F8 reconciliation `195b0f3`. Semantic checks below still apply. |
| `fix/3e-classfile-combined` | `c290cdf` | Clean (no overlapping source edits) | Disjoint `classfile/` changes plus the same 2 parity cases. |

## 2. File-by-File Reconciliation Notes

### `cli/typed.blood`

| Item | `fix/3d-combined` (`523c2b2`) | `fix/3f-combined` (`195b0f3`) | Required reconciliation |
| --- | --- | --- | --- |
| `is_valid_diag_limit` + `harmless` | `harmless` at lines `112-119`; line `117` accepts any `.Some(_)` for `-Xmaxerrs` / `-Xmaxwarns`. | Adds `pub fn is_valid_diag_limit(s: str) -> bool` at lines `81-94`; gates `-Xmaxerrs` / `-Xmaxwarns` at lines `103-106`. | Auto-merges cleanly; verify `harmless` keeps `is_valid_diag_limit(v)` after merging `fix/3f-combined` alongside `TypedKeep` multi-JDK slot caching (lines `27-74`, `222-261`, `899-915`). |
| `typed_label` arity | **2-arg** `fn typed_label(opts: CompileOpts, dir: str) -> str` (lines `826-829`), length-prefixing `strip_trailing_slashes(dir)`, `output_jar`, `output_dir`. Called at lines `809` and `891`. Covered by `cli/typed_key_fix_tests.blood` (`35-64`). | **1-arg** `fn typed_label(opts: CompileOpts) -> str` (lines `608-612`), called at lines `604` and `674`. | **Must keep 2-arg `typed_label(opts, dir)`** from `fix/3d-combined` (`41cf0bb`). Any future merge of `fix/3e-cli-typed-edge-tests` (`91b1f2e`) will need `cli/typed_edge_tests.blood` lines `325, 328, 332` updated from 1-arg to 2-arg and adjusted for the length-prefixed key format. |
| WB-15 staging path | `compile_request` line `875` uses `redeye.worker.staging_dir_for_request(dir, root, std.sys.Process.pid().to_u64(), tag)`. | Unchanged from `c483b53`. | Keep `523c2b2` line `875` as-is. |
| `record_theirs` + eviction | `compile_request` line `891` calls `keep.record_theirs(typed_label(opts, dir), ...)`, defined at lines `899-915` (updates byte accounting and calls `keep.shrink(lbl, active_jdk)`). | Unchanged inline `keep.targets.modify(typed_label(opts), ...)` at line `674`. | Keep `523c2b2` `record_theirs` and its 2-arg `typed_label(opts, dir)` call. |
| AP half-B hook | `typed_options_refused` (lines `153-178`) still refuses `-proc:only` (line `155`) and JDK `< 23` classpath without `-proc:none` (line `173`). | Same; `harmless` intentionally excludes AP flags. | Do not widen `harmless`. Wire AP eligibility via `ap_halfb_gate` after merging `fix/3b2-ap-pr-b2-gate` (`598d340`) and `fix/3b2-ap-pr-b1-codec` (`124fa04`). |

### `ap/helper_java.blood` (F8 `-d`-only `mkdirs()` cross-check)

- `fix/3d-combined` (`523c2b2`) line `155`: still has `if ("-d".equals(a) || "-s".equals(a)) { new File(resolved).mkdirs(); }`.
- `fix/3f-combined` (`195b0f3`) line `228`: tightened back to `if ("-d".equals(a)) { new File(resolved).mkdirs(); }` (reconciling `31261b4`, which had reintroduced `|| "-s".equals(a)`), with matching assertion in `ap/helper_opts_fix_tests.blood` lines `152-160`.
- `ap/helper/ApHalfBHandler.java` (merged via `dbac226`) line `807`: `resolveArgsForCwd(String cwd, List<String> args, boolean createOutDir)` already parameterizes directory creation so `OP_RUN_AP` does not eagerly create `-s`.
- **Action on merge:** Accept `195b0f3` (`ap/helper_java.blood` line `228`) so `mkdirs()` stays `-d`-only. Also keep `31261b4`'s `takesValueOpt` additions (`-Xmaxerrs`, `-Xmaxwarns`, `-profile`, `-m`, `--module`, `--module-version`, `--default-module-for-created-files`, `--add-opens`).

### `cli/main.blood`

Neither `fix/3d-combined` nor `fix/3f-combined` modifies `cli/main.blood` relative to `c483b53`. Required follow-up edits when integrating 3F:

1. **Env kill-switch (`cli/force_javac.blood`, commit `b814fe3`):** Insert immediately before `match tier {` at line `548` (no `needs` change required; `std.sys.Host` includes `std.sys.Env`):
   ```blood
   if should_force_fallback(std.sys.Env.var("REDEYE_FORCE_JAVAC"), std.sys.Env.var("REDEYE_DISABLE_NATIVE")) {
       if opts.verbose { std.sys.Stdio.eprintln("[redeye] forced Normal fallback via env kill switch") }
       return compile_via_helper(opts, .Normal)
   }
   ```
   `compile_via_helper(opts, .Normal)` calls `emit_tier_trace`, so `REDEYE_TRACE=1` prints `[redeye] tier=Normal`.
2. **`compile_request` call site (line `554`):** Passes `(mut warm, opts, java_home, "", "0")`; compatible with `523c2b2` signature (default `digests = Map.new()`).
3. **Staging consistency (line `427`):** `using_staging` checks only `(opts.output_dir is .None) && (opts.output_jar is .Some(_))`, whereas `cli/worker_loop.blood` line `714` also includes `opts.ijar_path is .Some(_)`. Align if CLI invocations pass `--ijar` without `-d` or `--output`.
4. **Open §3F.4 items (intentionally unchanged in `a05805d`, see `docs/cli-diag-audit.md`):**
   - Zero-arg usage stream/exit code (lines `503-506`: stdout, exit `0`).
   - Daemon-mode merged stdout/stderr written to stderr (lines `445-447`).
   - I/O and jar/jdeps packing failures returning exit `1` instead of `3` (lines `465-494`, `560-563`).
5. **AP half-B hook (lines `579-582`):** `.Hotish` currently calls `compile_via_helper(opts, .Hotish)` unconditionally; two-phase AP dispatch hooks in here once `ap_halfb_gate` and `run_ap_codec` land.

### `cli/flags.blood`

Neither `fix/3d-combined` nor `fix/3f-combined` modifies `cli/flags.blood` relative to `c483b53`:

- `ImplicitMode` enum (lines `9-13`) and parsing for `-implicit:none` / `-implicit:class` (lines `383-386`) are already present; unknown `-implicit:*` values fall through to `extra_flags` (lines `451-456`).
- `takes_value` (lines `275-285`) already covers `-Xmaxerrs`, `-Xmaxwarns`, `-profile`, `-Xstdout`, `--system`, `--module`, `--module-version`, `--module-source-path`, `--upgrade-module-path`, `--processor-module-path`, `--patch-module`, `--add-modules`, `--limit-modules`, `--add-exports`, `--add-reads`, `--default-module-for-created-files`, and Bazel metadata flags.
- **Cross-wave note:** `--add-opens` is **not** in `takes_value` yet on `523c2b2` or `195b0f3` (it is added in `fix/3e-cli-flags-fixes` `3e9bea3`, which also validates `-source`/`--source` versions).

### `cli/worker_loop.blood`

Untouched by `fix/3f-combined`; all `fix/3d-combined` worker fixes are already in place:

- **WB-08 (request_id on decode error):** `redeye.worker.extract_work_request_id(payload)` wired in `run_worker_stream_pure` (line `603`) and `run_persistent_worker` (line `1008`).
- **WB-09 (verbosity gating):** `pub fn is_worker_verbose(opts_verbose: bool, req_verbosity: i32) -> bool` (line `77`) wired in `finalize_incremental_compile` (line `365`), `compile_worker_via_helper` (lines `754`, `867`), and `handle_work_request_fs` (line `947`).
- **WB-15 (sandbox containment & staging):** `resolve_sandbox_path` (line `68`, returning `Result<str, str>`) delegates to `redeye.worker.resolve_contained_sandbox_path` and is wired in `expand_argfiles_worker_fs` (line `638`), `compile_worker_via_helper` (lines `716`, `773`, `808`, `837`), and `write_worker_outputs` (lines `965`, `967`, `968`, `969`). `redeye.worker.staging_dir_for_worker_request` is wired at line `728`.
- **Kill-switch gap (`cli/force_javac.blood`):** Persistent worker mode dispatches from `cli/main.blood` lines `537-542`, bypassing line `548`. To honor `REDEYE_FORCE_JAVAC` / `REDEYE_DISABLE_NATIVE` in worker mode, add a `should_force_fallback(...)` check in `handle_work_request_fs` after `choose_tier(opts)` (line `923`) and before `if direct_reason is .Some(reason)` (line `933`), routing to `compile_worker_via_helper(opts, req, target_key, "env kill switch")`.
- **AP half-B hook (lines `930-935`):** `.Hotish` routes directly to `compile_worker_via_helper(opts, req, target_key, "annotation processors")`. Wire two-phase AP orchestration here once `run_ap_codec` and `ap_halfb_gate` are merged.
- **`compile_request` call (line `941`):** Passes `req.sandbox_dir`, `"${req.request_id}"`, and `input_digests(req.inputs)`.

## 3. AP Half-B Dependency Summary

Now present on `fix/3d-3f-combined-dryrun`:
- `ap/ap_halfb_core.blood` (pure state machine, arg sanitizer, framing validation, multi-round ledger, canonical UTF-8 sort, staging/commit planners, telemetry counters).
- `ap/helper/ApHalfBHandler.java` (standalone Java 8-25+ `OP_RUN_AP` handler with `createOutDir` parameterization matching F8).

Still unmerged (required before wiring AP half-B into `cli/typed.blood`, `cli/main.blood`, `cli/worker_loop.blood`, and `ap/helper_java.blood`):
- `fix/3b2-ap-pr-b1-codec` (`124fa04`) — `ap/run_ap_codec.blood`
- `fix/3b2-ap-pr-b1-java` (`4d74c6c`) — `docs/ap-halfb-java-handler.md`
- `fix/3b2-ap-pr-b2-gate` (`598d340`) — `cli/ap_halfb_gate.blood` (enforces `REDEYE_AP_HALFB=1`, F6 JDK `< 23` implicit guard, mixed Lombok refusal, and F8 `-s` checks)
