# Worker Cache Tail Fixes Reconciliation (`70ec385` vs `ab3686f`)

Comparison of `fix/3e-worker-cache-tail-fixes` (`70ec385`) against `fix/redeye-wave2-master` (`ab3686f`), applying only the clean, unambiguous missing fixes on `fix/3e-worker-cache-check`.

## 1. Already Landed on `ab3686f` (Not Overwritten)

- **WC-04 (`emit/jparse.blood` `file_abi_hash`)**: Already landed via `8b21036` and hardened in `a966407` (see `docs/emit-abihash-audit.md`). `ab3686f` includes `MAX_ABI_HASH_DEPTH = 32`, `unit.imports`, recursive `nested_types`, final/interface field initializers, annotation list length prefixes, ctor/method parameter names, `@interface` implicit constant fields (`kind_tag == 2 || kind_tag == 5`), interface `default` vs abstract (`m.has_body`), and annotation element `default` values.
  - Note: `70ec385` additionally hashed `t.enum_const_args` and full bodies of `Expr.Lambda`/`Expr.SwitchExpr`/`Expr.AnonClass` inside final field initializers. Per JLS §13.4, enum constant constructor arguments are not part of binary method/field signatures; `emit/jparse.blood` was left untouched on `ab3686f` to preserve `kind_tag == 5`, `m.has_body`, annotation defaults, and bounded recursion.
- **WC-10 / WC-12 / WC-14 (live path in `cli/typed.blood`)**:
  - `typed_label(opts, dir)` already includes normalized `sandbox_dir`, `output_jar`, and `output_dir` (2-arg signature from `41cf0bb`).
  - `compile_typed_request` already rejects duplicate source paths (`"$p is given twice"` at line 1618).
  - `compile_typed_request` already passes config `facts` (lines 1656–1658) and `JarAt` digests (line 1646).

## 2. Missing Fixes Applied in This Branch

- **WC-01 (`cli/worker_loop.blood`)**: Added `pure_config_hash(opts)` covering effective major version, release/source/target, debug_info, parameters, nowarn, werror, incremental, proc_mode, implicit_mode, output paths, classpath/module_path/processors/processor_path, xlint, xplugins, and extra_flags.
- **WC-02 (`cli/worker_loop.blood`)**: Added `pure_dep_digests_hash(opts, req_inputs, src_set)` covering classpath, module_path, processor_path, and sorted non-source `.jar` inputs, failing closed (`cacheable = false`) when any declared dependency lacks a digest, has an empty digest, or has conflicting duplicate digests.
- **WC-07 (`emit/bytecode.blood`, `cli/worker_loop.blood`)**: Added `emit_all_rich_units_grouped_with_cp` (with `emit_all_rich_units_with_cp` flattening it) so `finalize_incremental_compile` attributes emitted classes strictly to their owning unit index with zero `per_file_classes[0]` fallback. Replaced `resolve_internal_name` in `unit_internal_prefixes` with recursive `unit_type_internal_name` conversion.
- **WC-08 (`cli/worker_loop.blood`)**: Added `unit_exported_symbols_nested` for recursive nested-type exports (deduplicated) and built `--ijar` via `strip_class_to_header` over `all_classes` so secondary top-level types, nested types, and unchanged cached classes are preserved.
- **WC-09 / WC-13a (`cli/worker_loop.blood`)**: Added domain-separated `hash_tagged_bytes` (`DIGEST_TAG_INPUT = 1u8`, `DIGEST_TAG_CONTENT = 2u8`) and `build_input_digest_map_checked` (using `Map.lookup`) to fail closed on conflicting duplicate `WorkerInput` digests (including empty vs non-empty), and removed the `0u64` digest fallback in `handle_work_request_pure`.
- **WC-10 (`cli/worker_loop.blood`)**: Added `pure_target_cache_key` replacing the shared `"<default>"` key in `handle_work_request_pure` with a length-prefixed key containing normalized `sandbox_dir`, target label, output flags, `pure_config_hash`, and `pure_dep_digests_hash` (marked uncacheable when all target identities are absent).
- **WC-13b (`cli/worker_loop.blood`)**: Hardened live `input_digests` to drop paths with conflicting duplicate `WorkerInput` digests (including empty vs non-empty) so callers fall back to disk reads instead of accepting last-write-wins digests.
- **WC-14 (`cli/worker_loop.blood`)**: Rejected duplicate source paths (exit code 2) in `handle_work_request_pure`.
- **WC-15 (`cli/worker_loop.blood`)**: Documented `handle_work_request_pure` as the legacy/test-only path (live stdio uses `WorkerLoopState.typed`). Kept the `mut cache` parameter on `run_persistent_worker` / `handle_work_request_fs` unchanged to avoid signature churn.
- **Tests (`cli/worker_cache_tail_tests.blood`)**: Added pure unit tests for WC-01, WC-02, WC-07, WC-08, WC-09, WC-10, WC-13a, WC-13b, and WC-14 (omitting `70ec385`'s `enum_const_args` assertion since `emit/jparse.blood` is preserved on `ab3686f`).

## 3. Preserved Invariants

- **WB-08**: `redeye.worker.extract_work_request_id(payload)` echoed on decode error in `run_worker_stream_pure` and `run_persistent_worker`.
- **WB-09**: `is_worker_verbose(opts.verbose, req.verbosity)` gating preserved; `verbosity: i32` parameter retained on `finalize_incremental_compile` and forwarded from `handle_work_request_pure`.
- **WB-15**: `resolve_sandbox_path` sandbox containment untouched.
- **2-arg `typed_label(opts, dir)`** and **`is_valid_diag_limit`**: `cli/typed.blood` untouched.
- **`kind_tag == 5`**, **`m.has_body`**, and annotation defaults: `emit/jparse.blood` untouched.
- **Env kill-switch (`should_force_fallback`)**: `cli/worker_loop.blood` live path untouched.
- **F8 `-d`-only**: `ap/` untouched.

## 4. Deferred / Out of Scope

Carried forward as noted in `70ec385`: WC-03, WC-05/WC-06/WC-11/WC-16, WC-15 live `TargetCache` parameter removal, WC-17, WC-18 (`file_ref_names` package/import resolution), and passing a pure `ClasspathIndex` resolver into `handle_work_request_pure`.

## 5. Verification Status

Pure-authoring task: Blood compiler (`blood`, `bb.sh`), `javac`, and `redeye` were **not** run. All Blood edits and tests are uncompiled and unrun.
