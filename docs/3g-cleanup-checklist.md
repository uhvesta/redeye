# 3G Hygiene and `emit/` Removal-Readiness Audit

Audit baseline: commit `812a267` (`f1fbfbc` + cherry-picked `1d73ef4` on `stage/redeye-w3-plus14`; original audit baseline `557d4f1` on `fix/3g-emit-audit`).
Scope: read-only verification of `emit/` references, `REMAINING.md` §3G items, dead-code candidates, and manifest state across 900 tracked files (§6 scan remains from `557d4f1` across 847 tracked files). No files under `emit/` or `ir/` were deleted and no `LICENSE` file was added.

---

## 1. Verdict: `emit/` Is **NOT** Ready for Blind Deletion at `812a267`

Although `emit/` is superseded by `gen/` for real compilation (`docs/architecture.md:20`), `redeye.emit` is still wired into the workspace manifest, `cli/package.blood`, the pure in-memory worker path in `cli/worker_loop.blood`, and one `cli/` unit test file (`cli/worker_cache_tail_tests.blood`).

Summary counts outside `emit/`:

- **16 matching lines / 16 symbol occurrences** of `redeye.emit.<sym>` in `cli/` (15 in `cli/worker_loop.blood`, 1 in `cli/worker_cache_tail_tests.blood`; 0 in `ap/`, `classfile/`, `gen/`, `ir/`, `worker/`).
- **2 manifest references** (`workspace.blood:2`, `cli/package.blood:10`; `worker/package.blood` no longer depends on `redeye.emit`).
- **0 references** in `bazel/`, `tools/`, or `package.lock`.
- **Note on live worker path:** `cli/main.blood:490` invokes `run_worker_stdio()` -> `run_persistent_worker()` -> `handle_work_request_fs()` (`cli/worker_loop.blood:1274-1396`), which does **not** call `handle_work_request_pure()` or any `redeye.emit` helper. Only the pure in-memory worker API (`handle_work_request_pure`, `run_worker_stream_pure`, `unit_exported_symbols_nested`, and their internal helpers) and `cli/worker_cache_tail_tests.blood:326` depend on `redeye.emit` (`pure_config_hash`, `pure_dep_digests_hash`, and `pure_target_cache_key` now use local FNV-1a helpers).

---

## 2. Exact `emit/` and `redeye.emit` References

### 2.1 Workspace & Package Manifests

| File | Line | Content | Status |
| --- | --- | --- | --- |
| `workspace.blood` | 2 | `members: ["classfile", "gen", "ir", "emit", "ap", "worker", "cli"]` | Remove `"emit"` after unblocking `cli/` |
| `cli/package.blood` | 10 (was 11) | `Dep { name: "redeye.emit", source: .Workspace }` | Needed until §2.2 & §2.3 are cleaned up |
| `worker/package.blood` | 8 (removed) | `Dep { name: "redeye.emit", source: .Workspace }` | **Removed** (0 refs in `worker/` across all 75 `pub` `redeye.emit` symbols) |
| `{ap,worker,emit,cli}/package.blood` | 7/7/7/10 (removed) | `Dep { name: "redeye.ir", source: .Workspace }` | **Removed** (0 `redeye.ir` refs across all 82 `pub` symbols in `ap/`, `worker/`, `emit/`, `cli/`) |

### 2.2 Production Source (`cli/worker_loop.blood`, 15 lines / 15 occurrences)

`FNV_OFFSET_BASIS`, `FNV_PRIME`, `fnv1a_byte`, `fnv1a_u64`, and `fnv1a_str_update` were extracted locally into `cli/worker_loop.blood:339-365` in `52135e6`, so `pure_config_hash` and `pure_dep_digests_hash` no longer reference `redeye.emit`.

| Lines | Symbol(s) | Function / Struct |
| --- | --- | --- |
| 86 | `redeye.emit.ParsedUnit` | `unit_exported_symbols` (dead helper; 0 callers in repo) |
| 122 | `redeye.emit.TypeDecl` | `collect_internal_prefixes_td` |
| 129 | `redeye.emit.ParsedUnit` | `unit_internal_prefixes` |
| 147 | `redeye.emit.TypeDecl` | `collect_exported_symbols_td` |
| 172 | `redeye.emit.ParsedUnit` | `unit_exported_symbols_nested` |
| 602, 603 | `redeye.emit.ParsedUnit`, `redeye.emit.RichParsedUnit` | `CompiledUnitInfo` |
| 643, 648 | `redeye.emit.RichParsedUnit`, `redeye.emit.emit_all_rich_units_grouped_with_cp` | `finalize_incremental_compile` |
| 878, 883, 885 | `parse_java_rich`, `file_abi_hash`, `file_ref_names` | `handle_work_request_pure` (changed files loop) |
| 922, 927, 929 | `parse_java_rich`, `file_abi_hash`, `file_ref_names` | `handle_work_request_pure` (affected dependents loop) |

### 2.3 Unit Tests (`cli/`, 1 line / 1 occurrence)

| File | Line | Symbol(s) | Test |
| --- | --- | --- | --- |
| `cli/worker_cache_tail_tests.blood` | 326 | `redeye.emit.parse_java` | `"wc08 unit_exported_symbols_nested includes nested types deduplicated"` |

`cli/typed_edge_tests.blood:496` and `cli/worker_loop_tests.blood:302` were migrated to `redeye.classfile.emit_class` in `4f0574a` and no longer reference `redeye.emit`.

Additional indirect test callers of `handle_work_request_pure`, `run_worker_stream_pure`, `pure_config_hash`, and `pure_target_cache_key`: `cli/worker_cache_tail_tests.blood`, `cli/worker_loop_tests.blood`, `cli/worker_wb08_wb09_tests.blood`.

### 2.4 Distinct `redeye.emit` Symbols Referenced Outside `emit/`

| Symbol | Defined in | Occurrences | Disposition (move to `cli/` vs switch to `gen/`) |
| --- | --- | ---: | --- |
| `ParsedUnit` | `emit/jparse.blood:394` | 4 | **Switch to `gen/` + `langserve`** AST (or retire pure path; 1 ref is dead `unit_exported_symbols`) |
| `TypeDecl` | `emit/jparse.blood:374` | 2 | **Switch to `gen/` + `langserve`** type-decl node (or retire pure path) |
| `RichParsedUnit` | `emit/jparse.blood:400` | 2 | **Switch to `gen/` + `langserve`** attributed unit (or retire pure path) |
| `parse_java_rich` | `emit/jparse.blood:2812` | 2 | **Switch to `gen/` + `langserve`** parse/attr entry (or retire pure path) |
| `emit_all_rich_units_grouped_with_cp` | `emit/bytecode.blood:7573` | 1 | **Switch to `gen/`** (`redeye.gen.Gen.file`, grouped per input unit) |
| `file_abi_hash` | `emit/jparse.blood:3132` | 2 | **No `redeye.gen` equiv yet** — derive from `langserve` attributed API or move to `cli/`/`worker/` when retiring `emit/` |
| `file_ref_names` | `emit/jparse.blood:3367` | 2 | **No `redeye.gen` equiv yet** — derive from `langserve` attributed refs or move to `cli/`/`worker/` when retiring `emit/` |
| `parse_java` | `emit/jparse.blood:2833` | 1 | **Test only** (`cli/worker_cache_tail_tests.blood:326`): switch to `langserve` + `gen/` (or retire with `unit_exported_symbols_nested`) |

(`FNV_OFFSET_BASIS`, `fnv1a_byte`, `fnv1a_u64`, `fnv1a_str_update`, and `emit_class` now have **0** `redeye.emit` references outside `emit/`.)

### 2.5 Documentation References

- `REMAINING.md:150` (§3G: "remove the old `emit`")
- `docs/architecture.md:20` (notes `emit/` is legacy, still in `workspace.blood`, referenced only by `cli/`, superseded by `gen/`)
- `docs/3g-worker-loop-emit-decoupling.md` (decoupling plan for `cli/worker_loop.blood`)
- `docs/emit-abihash-audit.md:3,5,13,21,23,46`
- `docs/merge-plan.md:89,131,137,139,253,269` (notes `fix/3g-emit-cleanup` branch plan and post-merge checklist item 5)
- `docs/worker-cache-tail-reconcile.md:7,8,18,25,33`

---

## 3. Unblocking Steps for Later `emit/` Removal PR

1. ~~Remove the unused `redeye.emit` dep from `worker/package.blood:8`.~~ (Done on `fix/3g-unused-emit-dep`, along with unused `redeye.ir` deps in `ap/`, `worker/`, `emit/`, `cli/`.)
2. ~~Move `FNV_OFFSET_BASIS`, `fnv1a_byte`, `fnv1a_u64`, and `fnv1a_str_update` out of `redeye.emit` in `cli/worker_loop.blood`.~~ (Done in `52135e6`: defined locally in `cli/worker_loop.blood:339-365`.)
3. Remove dead `unit_exported_symbols` (`cli/worker_loop.blood:86`).
4. Decide fate of the pure in-memory worker path (`handle_work_request_pure`, `run_worker_stream_pure`, `finalize_incremental_compile`, `CompiledUnitInfo`, `unit_exported_symbols_nested`, `unit_internal_prefixes`, `collect_*_td`):
   - Either re-target it to `langserve` + `redeye.gen` (or `redeye.classfile` fixture bytes in tests), or retire the `emit`-backed pure path in favor of testing `handle_work_request_fs` / `redeye.gen`.
5. ~~Update `cli/typed_edge_tests.blood` and `cli/worker_loop_tests.blood` to build test `.class` bytes via `redeye.classfile.emit_class` instead of `redeye.emit.parse_java` + `redeye.emit.emit_class`.~~ (Done in `4f0574a`: `cli/typed_edge_tests.blood:496`, `cli/worker_loop_tests.blood:302`. Only `cli/worker_cache_tail_tests.blood:326` remains.)
6. Port any still-desired test coverage from `emit/*_tests.blood` (42 tests total across 4 files) before deleting `emit/`.
7. Delete `emit/` and remove `"emit"` from `workspace.blood:2` and `redeye.emit` from `cli/package.blood:10`.
8. Reconcile `docs/architecture.md:20`, `docs/merge-plan.md:269`, and `REMAINING.md:150` (and mark `docs/emit-abihash-audit.md` as historical or remove if superseded). (`docs/architecture.md:20` is already updated to note only `cli/` references `emit/`.)

---

## 4. Files Safe to Remove in a Later Cleanup PR (Dead Code Inventory)

### 4.1 Immediately Unreferenced Outside `emit/` (once `emit/` cleanup begins)

- `emit/incremental.blood` (228 lines): `IncrementalTarget` has **0 code references** outside `emit/` (only doc mentions in `docs/emit-abihash-audit.md`).
- `emit/lib.blood` (3 lines): `EMIT_VERSION` has **0 references** anywhere outside `emit/lib.blood`.
- `emit/abi_hash_edge_tests.blood` (73 lines, 6 tests): tests `emit/jparse.blood` only.
- `emit/jparse_abi_hash_tests.blood` (88 lines, 7 tests): tests `emit/jparse.blood` only.
- `emit/jparse_modern_tests.blood` (549 lines, 7 tests): tests `emit/jparse.blood` only.
- `emit/emit_tests.blood` (686 lines, 22 tests): tests `emit/bytecode.blood` only.

### 4.2 Blocked Only by §2.2-§2.3

- `emit/bytecode.blood` (7,662 lines)
- `emit/jparse.blood` (3,424 lines)
- `emit/package.blood` (8 lines)

Total `emit/`: 9 files, 12,721 lines, 42 tests.

### 4.3 Other Dead / Unused Dependency Observations

- `cli/worker_loop.blood:86`: `priv fn unit_exported_symbols(...)` has 0 callers.
- `worker/package.blood:8`: unused `redeye.emit` dependency (**removed** on `fix/3g-unused-emit-dep`).
- `redeye.ir` (`ir/`, 7 files, 82 `pub` symbols): **0 `redeye.ir.` call-site references** and 0 `pub` symbol matches outside `ir/` (only an unrelated private `fn method_desc` in `emit/bytecode.blood:384`). Unused `Dep` entries **removed** from `ap/package.blood:7`, `cli/package.blood:10`, `emit/package.blood:7`, and `worker/package.blood:7` on `fix/3g-unused-emit-dep` (`ir/` itself and `workspace.blood` remain intact).

---

## 5. `REMAINING.md` §3G Item Status

`REMAINING.md:148-152` lists:

1. **"`wip/gen-tests` (63 tests, never run)"** — **Stale doc entry.** All 7 test files from `origin/wip/gen-tests` (`f364549`) are already present in `gen/` at `812a267` with identical line and test counts (12 + 10 + 10 + 14 + 1 + 9 + 7 = **63 tests**):
   - `gen/classes_tests.blood` (356 lines, 12 tests)
   - `gen/concat_lambda_tests.blood` (194 lines, 10 tests)
   - `gen/control_tests.blood` (324 lines, 10 tests)
   - `gen/expr_tests.blood` (332 lines, 14 tests)
   - `gen/helper_tests.blood` (1,199 lines, 1 test; differs only by 3 `src.clone()` updates at lines 431, 438, 445)
   - `gen/switch_tests.blood` (368 lines, 9 tests)
   - `gen/try_tests.blood` (271 lines, 7 tests)
   - Total `gen/` now contains 415 tests. Verify test execution in a normal build/test session and update `REMAINING.md:150`.
2. **"remove the old `emit`"** — **Blocked** by `cli/worker_loop.blood` and 1 `cli/` test file (`cli/worker_cache_tail_tests.blood:326`); see §§1-3 above.
3. **"choose a licence"** — **Open (user decision required).** No `LICENSE`, `COPYING`, or `NOTICE` file exists at repo root. Do **not** commit a license without explicit user selection.
4. **Clean-room rule (no GPL javac source)** — Re-affirmed; no findings in this audit.

### Additional Public-Repo Hygiene Gaps

- No root `README.md` (only `REMAINING.md` and `tools/parity_cases/jdk_versions/README.md`).
- No `CONTRIBUTING.md`, `SECURITY.md`, or `.github/` CI workflow files (only `.gitignore` at repo root).
- `REMAINING.md:145` still states "`pq.sh` and `gcj/` still need porting from `wip/harness`", although both `tools/corpus/pq.sh` and `tools/corpus/gcj/` exist at `812a267` (and line 13 already says they are ported).

---

## 6. Secret, Email, URL, and Host-Path Scan (`557d4f1`)

Scanned all 847 tracked files at `557d4f1` (not re-run at `812a267`; excluding `Gen\.secret|g\.secret` and multi-platform JDK discovery globs such as `~` + `/.local-jdks/*`, `Library/Java/JavaVirtualMachines/*`, `usr/lib/jvm/*`, and `usr/libexec/java_home`).

- **Secrets / API keys / tokens / private keys:** **0 leaks.** Only false-positive Java fixture field/method identifiers named `secret` / `sSecret` / `secretAdd` in `tools/fixtures/14_inner_classes.java`, `tools/fixtures/29_inner_nestmates.java`, and `tools/parity_cases/java8_types/InnerChains.java`, plus a boolean variable `in_token` in `cli/flags.blood:181-261`.
- **Emails:** **0 real email addresses.** Only Java annotations (`@UtilityClass`, `@SuppressWarnings`, `@java.lang.annotation.Retention`) and `@argfile` test fixtures (`@inner.params`, `@extra.args`, `@self.args`, `@left.args`, `@right.args`, `@shared.args`, `@@literal.flag`, `@@@triple.params`).
- **`file:` scheme URLs:** **0 hits.**
- **Real user/machine paths:** **0 leaks.** Hits found are synthetic unit-test placeholders or standard runtime temp paths:
  - `ap/ap_edge_tests.blood:299-305` (synthetic `<home>/u` placeholder)
  - `ap/ap_tests.blood:139-144,246,253,271-278` (synthetic Bazel macOS path `private/var/<tmp>/_bazel_a`, `workspace/proj`, and `Users/dev` placeholders)
  - `tools/test_bazel_worker.py:696,704` (synthetic `<home>/u` placeholder)
  - `cli/main.blood:418` (runtime staging fallback under system temp dir `redeye-helper-out-${pid}`; consider respecting `TMPDIR` or `XDG_RUNTIME_DIR` for non-Unix/multi-user hardening)
  - `REMAINING.md:127` (historical note documenting fix for missing `var/empty` on Ubuntu)
  - Unit-test synthetic temp paths (`tmp/...`) in `ap/ap_edge_tests.blood`, `ap/ap_halfb_core_tests.blood`, `ap/ap_tests.blood`, `cli/ap_halfb_wire_tests.blood`, `cli/flags_3c3d_edge_tests.blood`, `cli/worker_dir_parity_tests.blood`, `tools/harness/build_dropin.py` (docstring example), `tools/harness/test_incfuzz_utils.py`, `tools/test_diag_stream_contract.py`.
- **Note on multi-platform JDK discovery & docs:** `ap/live.blood`, `tools/corpus/corpus.py`, `tools/corpus/pq.sh`, `tools/corpus/scale_bench.py`, `tools/corpus/gcj/{_env.sh,common.py}`, `tools/harness/{ap_parity.py,build_dropin.py,incbench.py}`, `tools/oracle.py`, and `tools/oss_junit_test.py` contain legitimate JDK discovery globs. `ap/java_home_linux_tests.blood` and `ap/ap_tests.blood:319-333` test `usr/lib/jvm` candidate selection.
- **Note on script permissions:** 20+ `.py`/`.sh` files under `tools/` (e.g. `tools/corpus/gcj/*.py`, `tools/flags_test.py`, unit tests) are mode `100644`; fine when invoked via `python3`, though worth reviewing if direct execution is expected.
