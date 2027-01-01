# 3G `cli/worker_loop.blood` `redeye.emit` Decoupling Analysis & Plan

Baseline commit: `557d4f1` (`stage/redeye-w3-ultra-6`).
Branch: `fix/3g-worker-loop-emit-plan`.
Audit input: `docs/3g-cleanup-checklist.md` (commit `ff9aaca`).

> **Note:** This branch is pure-authoring only. The Blood edits in `cli/worker_loop.blood` are **UNCOMPILED and UNRUN** and must be verified with `blood test` in a build session before merging or deleting `emit/`.

---

## 1. What Was Done on This Branch

1. **Extracted the 4 FNV-1a 64-bit pure helpers** (`FNV_OFFSET_BASIS`, `fnv1a_byte`, `fnv1a_u64`, `fnv1a_str_update`, plus `FNV_PRIME`) verbatim from `emit/jparse.blood:7-33` into `cli/worker_loop.blood:334-360` as module-private `const` / `priv fn` definitions.
   - Exact parameter types, return types, constants, and little-endian `u64` byte order are preserved for zero behavioral change.
   - `redeye.worker.hash_bytes` (`worker/target_cache.blood:7-20`) was intentionally **not** substituted because it appends a 3-round avalanche finalizer (`worker/target_cache.blood:14-18`), which would produce different hashes from `emit/jparse.blood`'s raw FNV-1a.
   - All 32 lines / 35 occurrences in `hash_cfg_bool`, `hash_cfg_opt_u16`, `hash_cfg_opt_str`, `hash_cfg_str_vec`, `pure_config_hash`, and `pure_dep_digests_hash` (`cli/worker_loop.blood:334-474` at `557d4f1`, now `362-502`) now call the local helpers.
   - Public API signatures of `pure_config_hash`, `pure_dep_digests_hash`, and `pure_target_cache_key` are unchanged.
2. **Left `emit/` and all package manifests intact.**
   - No files under `emit/` were deleted or modified.
   - `cli/package.blood:11`, `worker/package.blood:8`, and `workspace.blood:2` are unchanged.
   - `cli/typed_edge_tests.blood`, `cli/worker_loop_tests.blood`, and `cli/worker_cache_tail_tests.blood` are unchanged (see §4 for exact replacement patches).

**Resulting `redeye.emit.*` count in `cli/`:**

| State | Matching lines | Symbol occurrences | Distinct symbols |
| --- | ---: | ---: | ---: |
| Baseline (`557d4f1`) | 52 | 55 | 13 |
| After FNV-1a extraction (this branch) | 20 | 20 | 9 |

The live persistent worker path (`cli/main.blood:490` -> `run_worker_stdio` -> `run_persistent_worker` -> `handle_work_request_fs` -> `compile_request` in `cli/typed.blood`) already runs on `langserve` + `redeye.gen` and has **0** `redeye.emit.*` dependencies.

---

## 2. Classification of All 13 `redeye.emit.*` Symbols Used in `cli/`

| # | Symbol | Defined in | Baseline occs (`557d4f1`) | File & line refs (post-edit `cli/worker_loop.blood` in parens) | Classification | Disposition |
| ---: | --- | --- | ---: | --- | --- | --- |
| 1 | `FNV_OFFSET_BASIS` | `emit/jparse.blood:7` | 2 | `cli/worker_loop.blood:362, 412` | Small pure helper | **Done on this branch** — copied to `cli/worker_loop.blood:334` as `const` |
| 2 | `fnv1a_byte` | `emit/jparse.blood:10` | 15 | `cli/worker_loop.blood:335, 340, 341, 347, 348, 368-371, 378-380, 383-385` | Small pure helper | **Done on this branch** — copied to `cli/worker_loop.blood:337` as `priv fn` |
| 3 | `fnv1a_u64` | `emit/jparse.blood:14` | 11 | `cli/worker_loop.blood:340, 353, 363, 415, 423, 426, 434, 437, 445, 462, 470` | Small pure helper | **Done on this branch** — copied to `cli/worker_loop.blood:341` as `priv fn` |
| 4 | `fnv1a_str_update` | `emit/jparse.blood:27` | 7 | `cli/worker_loop.blood:347, 355, 371, 422, 433, 444, 469` | Small pure helper | **Done on this branch** — copied to `cli/worker_loop.blood:354` as `priv fn` |
| 5 | `emit_class` | `emit/bytecode.blood:7130` | 2 | `cli/typed_edge_tests.blood:464`, `cli/worker_loop_tests.blood:270` | Replaced by `redeye.classfile.*` | Replace both test fixtures with `redeye.classfile.ClassModel` + `MethodBuilder` + `redeye.classfile.emit_class` (see `classfile/classfile_tests.blood:48-107`) |
| 6 | `parse_java` | `emit/jparse.blood:2833` | 3 | `cli/typed_edge_tests.blood:461`, `cli/worker_loop_tests.blood:267`, `cli/worker_cache_tail_tests.blood:326` | Mixed: 2 replaced by `redeye.classfile.*` fixtures; 1 legacy pure-worker test | Lines 461 & 267 disappear with `emit_class` replacement; line 326 only feeds `unit_exported_symbols_nested` (legacy pure path) |
| 7 | `ParsedUnit` | `emit/jparse.blood:394` | 4 | `cli/worker_loop.blood:81, 124, 167, 569` (post: `81, 124, 167, 597`) | Dead helper / legacy pure in-memory worker | Line 81 (`unit_exported_symbols`) and line 569/597 (`CompiledUnitInfo.unit`) are completely dead; lines 124 & 167 only serve `handle_work_request_pure` (and test `wc08`) |
| 8 | `TypeDecl` | `emit/jparse.blood:374` | 2 | `cli/worker_loop.blood:117, 142` | Dead helper / legacy pure in-memory worker | Line 117 (`collect_internal_prefixes_td`) only populates unread `CompiledUnitInfo.prefixes`; line 142 (`collect_exported_symbols_td`) only serves `unit_exported_symbols_nested` |
| 9 | `RichParsedUnit` | `emit/jparse.blood:400` | 2 | `cli/worker_loop.blood:570, 610` (post: `598, 638`) | Legacy pure in-memory worker | Only used by `CompiledUnitInfo` / `finalize_incremental_compile` / `handle_work_request_pure` |
| 10 | `emit_all_rich_units_grouped_with_cp` | `emit/bytecode.blood:7573` | 1 | `cli/worker_loop.blood:615` (post: `643`) | Legacy pure in-memory worker (superseded by `redeye.gen.Gen`) | Only called from `finalize_incremental_compile` <- `handle_work_request_pure` |
| 11 | `parse_java_rich` | `emit/jparse.blood:2812` | 2 | `cli/worker_loop.blood:845, 889` (post: `873, 917`) | Legacy pure in-memory worker (superseded by `langserve` / `java_frontend`) | Only called from `handle_work_request_pure` |
| 12 | `file_abi_hash` | `emit/jparse.blood:3132` | 2 | `cli/worker_loop.blood:850, 894` (post: `878, 922`) | Legacy pure in-memory worker | Only called from `handle_work_request_pure` |
| 13 | `file_ref_names` | `emit/jparse.blood:3367` | 2 | `cli/worker_loop.blood:852, 896` (post: `880, 924`) | Legacy pure in-memory worker | Only called from `handle_work_request_pure` |

---

## 3. Additional Dead Code Discovered in `cli/worker_loop.blood`

Safe to delete independently of the pure-worker decision (0 callers anywhere in the repo):

- `priv fn unit_exported_symbols(...)` (`cli/worker_loop.blood:81-91`) — 0 callers.
- `priv fn class_belongs_to_prefixes(...)` (`cli/worker_loop.blood:176-184`) — 0 callers (WC-07 removed prefix fallback in `finalize_incremental_compile`).
- `priv fn build_input_digest_map(...)` (`cli/worker_loop.blood:286-288`) — 0 callers (superseded by `build_input_digest_map_checked`).
- `CompiledUnitInfo.prefixes` (`568` / post `596`), `unit_internal_prefixes` (`124-130`), and `collect_internal_prefixes_td` (`117-122`) — computed at `853, 897` (post `881, 925`) and stored, never read.
- `CompiledUnitInfo.unit` (`569` / post `597`) — populated at `876, 911` (post `904, 939`), never read (only `info.rich_unit` is passed to `emit_all_rich_units_grouped_with_cp`).

---

## 4. Indirect Test Callers of the Legacy Pure Worker API

`handle_work_request_pure`, `run_worker_stream_pure`, and `unit_exported_symbols_nested` are exercised only by these tests:

| File | Tests | Notes |
| --- | --- | --- |
| `cli/worker_loop_tests.blood` | lines `52` (`handle_work_request_pure`), `118` (`handle_work_request_pure`), `212` (`run_worker_stream_pure`) | Lines `266` (`strip_class_to_header`) and `289` (`filter_javac_extra_flags`) do **not** use the pure worker loop |
| `cli/worker_cache_tail_tests.blood` | lines `133` (`wc01`), `254` (`wc07`), `324` (`wc08 unit_exported_symbols_nested`), `338` (`wc08 ijar`), `445` (`wc14`) | Lines `112` (`pure_config_hash`), `186` (`pure_target_cache_key`), `400` (`hash_tagged_bytes` / `build_input_digest_map_checked`), and `423` (`input_digests`) do **not** require `redeye.emit` |
| `cli/worker_wb08_wb09_tests.blood` | lines `135` (`wb08 run_worker_stream_pure`), `188` (`wb09 handle_work_request_pure`) | Lines `50`, `113` (`extract_work_request_id`), and `178` (`is_worker_verbose`) do **not** require `redeye.emit` |

Note that `pure_config_hash`, `pure_dep_digests_hash`, and `pure_target_cache_key` are already **100% free of `redeye.emit`** after this branch's FNV-1a extraction.

---

## 5. Step-by-Step Decoupling Patch Plan

Execute in a follow-up PR where `blood test` can run after each step:

1. **Remove unused manifest edge in `worker/`**
   - Delete `Dep { name: "redeye.emit", source: .Workspace }` from `worker/package.blood:8`.
   - Zero code references exist in `worker/*.blood`.

2. **Delete dead helpers in `cli/worker_loop.blood`**
   - Remove `unit_exported_symbols` (`81-91`), `class_belongs_to_prefixes` (`176-184`), `build_input_digest_map` (`286-288`), `collect_internal_prefixes_td` (`117-122`), `unit_internal_prefixes` (`124-130`), and the unread `prefixes` / `unit` fields on `CompiledUnitInfo` (post-edit `596-597`, assignments `903-904` and `938-939`).
   - Eliminates 4 `redeye.emit` lines immediately (`81`, `117`, `124`, `597` = 4 occurrences).

3. **Replace the 2 `redeye.emit.parse_java` + `redeye.emit.emit_class` test fixtures with `redeye.classfile`**
   - `cli/typed_edge_tests.blood:461-464`: replace `parse_java` + `emit_class` for `demo/Sample` with a `redeye.classfile.ClassModel` (`major = 61u16`, `this_class = "demo/Sample"`, `super_class = "java/lang/Object"`, static final `int K = 7` with `Attr.ConstantValue`, static `inc(I)I` with `MethodBuilder` bytecode) and `redeye.classfile.emit_class(mut m)`.
   - `cli/worker_loop_tests.blood:267-270`: same replacement for `demo/Calc` (`major = 61u16`, `this_class = "demo/Calc"`, `super_class = "java/lang/Object"`, static final `int MAGIC = 42` with `Attr.ConstantValue`, static `add(II)I` with `MethodBuilder` bytecode).
   - Eliminates 4 `redeye.emit` lines (`parse_java` x2, `emit_class` x2).
   - Note: reuse the exact `ClassModel` / `FieldModel` / `MethodBuilder` / `emit_class` pattern from `classfile/classfile_tests.blood:48-107`.

4. **Resolve the legacy pure in-memory worker path** (choose one):
   - **Option A (recommended — minimal, matches live architecture):** Retire `handle_work_request_pure`, `run_worker_stream_pure`, `finalize_incremental_compile`, `CompiledUnitInfo`, `WorkerArtifacts`, `WorkerHandleResult`, `WorkerRunStats`, `is_body_only_edit`, `unit_exported_symbols_nested`, and `collect_exported_symbols_td` (`cli/worker_loop.blood`).
     - Keep `pure_config_hash`, `pure_dep_digests_hash`, `pure_target_cache_key`, `hash_tagged_bytes`, `build_input_digest_map_checked`, `unit_type_internal_name`, `is_worker_verbose`, `input_digests`, and all live `*_fs` / `run_persistent_worker` / `run_worker_stdio` code.
     - Preserve pure unit coverage where still valuable without `emit/`:
       - Keep `wc01` line `112`, `wc02/wc10` line `186`, `wc07` `unit_type_internal_name` assertions (lines `254-258`), `wc09/wc13a` line `400`, `wc13b` line `423`, `wb08` lines `50, 113`, `wb09` line `178`, `strip_class_to_header` (`worker_loop_tests.blood:266`), and `filter_javac_extra_flags` (`worker_loop_tests.blood:289`).
       - For `wb08` decode-error echo (`worker_wb08_wb09_tests.blood:135`), test `redeye.worker.decode_work_request` + `extract_work_request_id` + `encode_work_response_delimited` directly (or extract a small emit-free frame-dispatch helper from `run_persistent_worker`).
       - For incremental `TargetCache` reuse (`worker_loop_tests.blood:52, 118, 212`, `worker_cache_tail_tests.blood:133, 254, 338, 445`), rely on existing `worker/worker_tests.blood` + `cli/typed_keep_wb03_tests.blood` + `cli/worker_dir_parity_tests.blood` (or add a tiny mock-parser test in `worker/`).
       - Note: `wc08` `unit_exported_symbols_nested` (`cli/worker_cache_tail_tests.blood:324`) tests only the `emit`-AST symbol collector and has no live caller.
   - **Option B (keep in-memory handler):** Re-target `handle_work_request_pure` / `finalize_incremental_compile` / `unit_exported_symbols_nested` onto `langserve` + `redeye.gen.Gen` (matching `cli/typed.blood:1479-1493`).
     - Substantially larger change because `langserve` requires a `World`, JDK symbols, and `langserve.Stop` effect; it would also change `handle_work_request_pure`'s pure signature unless backed by a synthetic minimal JDK image.

5. **Run verification on `cli/`, `worker/`, and `classfile/`**
   - Verify `git grep -n "redeye\.emit" -- ':!emit' ':!docs' ':!REMAINING.md'` returns only `cli/package.blood:11` and `workspace.blood:2`.
   - Confirm `blood test` passes in `cli/`, `worker/`, and `classfile/`.

6. **Delete `emit/` and update workspace manifests** (separate PR after Step 5 and after confirming whether any of the 42 tests in `emit/*_tests.blood` need porting to `gen/`):
   - Remove `Dep { name: "redeye.emit", source: .Workspace }` from `cli/package.blood:11`.
   - Remove `"emit"` from `workspace.blood:2`.
   - Delete `emit/` (9 files, 12,722 lines).

7. **Reconcile documentation**
   - Update `REMAINING.md:150`, `docs/architecture.md:20`, `docs/merge-plan.md:269`, and mark `docs/emit-abihash-audit.md` / `docs/worker-cache-tail-reconcile.md` as historical as appropriate.

---

## 6. Clean-Room & Safety Check

- No GPL / JDK / javac source code was consulted or referenced.
- No local paths, emails, `file:` URLs, or secrets are included.
- `emit/` was not deleted, and `cli/worker_loop.blood`'s public API signatures are unchanged.
