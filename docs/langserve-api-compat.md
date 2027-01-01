# Cross-Repo `langserve` API Compatibility Audit

Pure-authoring read-only audit. Uncompiled / unrun (no build, test, or compiler tool was executed).

## Targets Audited

- `redeye` commits:
  - `a0924a4` (`stage/wave2-ultra-plus`) — ancestor of `557d4f1`, pinned to `langserve` `6bcdb06d` in `package.lock`, `cli/package.blood`, `gen/package.blood`
  - `557d4f1` (`stage/redeye-w3-ultra-6`) — pinned to `langserve` `6bcdb06d` in `package.lock`, `cli/package.blood`, `gen/package.blood`
  - `63ba8eb` (`feat(lint): enable 7 tested wave3 -Xlint categories and wire java_lint_order_unsure`) — branched from `f0fae6c` (not a descendant of `557d4f1`), pinned to `langserve` `6bcdb06d`
- `langserve` targets:
  - Pinned baseline: `6bcdb06daf1e3a1103b52c20d5759c4d2e71dfe8`
  - Wave 2b target: `934a7d83d07d1e9c471fb927d3f81047989342a4` (`fix/ls-wave2b-master`)
  - Wave 4 target: `4b925efd5c5df486883797a45ffcc1934d8bafd1` (`stage/ls-wave4-complete`)

## Verdict Summary

| `redeye` commit | vs `langserve` `934a7d83` (`fix/ls-wave2b-master`) | vs `langserve` `4b925efd` (`stage/ls-wave4-complete`) |
| --- | --- | --- |
| `a0924a4` | Public API: **YES** (internal `langserve` bug at `engine/java_session.blood:222` — see note below) | Public API: **YES** (`JLintFile.early`, `JLintClass.member`, `JavaImports.mod_names` are defaulted or unused as literals; `JTree.bad_soft` is unused) |
| `557d4f1` | Public API: **YES** (internal `langserve` bug at `engine/java_session.blood:222` — see note below) | Public API: **YES** (same as `a0924a4`; `cli/want_trace.blood:4` documents `Workspace.java_want_report`, which arrives in `4b925efd`) |
| `63ba8eb` | **NO** — requires `langserve.java_lint_order_unsure` and `JLintFile.early` (absent in `934a7d83`) | Public API: **YES** (calls `langserve.java_lint_order_unsure` and sets `JLintFile.early`, both present in `4b925efd`) |

> **Internal `langserve` `934a7d83` Blocker Note**
>
> `934a7d83` has a 1-line compile defect in `langserve` itself inside private helper `jar_class_at` (called by `Workspace.java_class_name`):
> - `engine/java_session.blood:221-222` calls `keys.len()` on the slice returned by `x.dir.keys_view()`.
> - Fixed in `langserve` commit `0a0dc080` (`keys.len() -> keys.len`), which is present in `4b925efd` (`engine/java_session.blood:299`) but **not** in `934a7d83`.
> - This is not a `redeye` call-site break, but pinning `redeye` directly to unmodified `934a7d83` will hit that internal `langserve` slice-`.len()` error unless `0a0dc080` (or `4b925efd`) is used.

---

## 1. Wave 2b (`6bcdb06d..934a7d83`) Public API Diff vs `redeye` (`a0924a4`, `557d4f1`)

Scope: all non-test `.blood` files under `engine/` and `java_frontend/` (44 changed/added files).

### 1.1 Modified, Removed, or Visibility-Changed `pub` Declarations

| `langserve` location (`934a7d83`) | Symbol | Change from `6bcdb06d` | Break risk | `redeye` `a0924a4` sites | `redeye` `557d4f1` sites | Status |
| --- | --- | --- | --- | --- | --- | --- |
| `engine/sem/ty.blood:134,161` | `World.jar_classes` | Field type `Map<u64, u64>` → `ClassTable` | Breaking if caller uses `Map`-only methods (`.keys_view()`, `.get()`, etc.); `.len()`, `.lookup()`, `.contains()`, `.insert()`, `.remove()`, `.clear()`, `.keys()` exist on `ClassTable` | `cli/typed.blood:1164` (`t.ws.w.jar_classes.len()`) | `cli/typed.blood:1299` (`t.ws.w.jar_classes.len()`) | Compatible (`ClassTable.len(t: ClassTable) -> u64` at `engine/idx/class_table.blood:36`) |
| `engine/sem/ty.blood:134,145,172` | `World` | Added defaulted `pub no_lombok: bool = false`, `pub java_view: Option<ModuleView> = .None` | Additive | `cli/typed.blood:839,992` (writes `no_lombok = true`) | `cli/typed.blood:965,1118` (writes `no_lombok = true`) | Compatible (no `World { ... }` literals in `redeye`) |
| `engine/sem/ty.blood:289,344` | `Q` | Added defaulted `pub no_unchecked: bool = false` | Additive | None | None | Compatible (no `Q { ... }` literals in `redeye`) |
| `engine/sem/java_ex.blood:1179` | `Q.java_narrow_const_ok` | `(q: Q, ...) -> bool` → `(mut q: Q, ...) -> bool needs { Stop }` | Breaking (`mut` receiver + `Stop` effect) | None (0 hits) | None (0 hits) | Compatible |
| `java_frontend/jdk.blood:49` | `JavaSession.open_with` | Added defaulted 4th param `lombok: bool = true` | Compatible at call sites; breaking only as 3-arg fn value | None (0 hits) | None (0 hits) | Compatible |
| `java_frontend/lib.blood:128` | `JavaSession` | Added defaulted `pub named: u64 = 0` and private `tree: langserve.JavaTree = langserve.JavaTree {}` | Additive | None (0 literals) | None (0 literals) | Compatible |
| `engine/sem/java_ty.blood:113` | `JavaImports` | Added **non-defaulted** `pub type_exact_dup: Map<u32, Vec<u32>>` | Breaking for external struct literals | None (0 hits) | None (0 hits) | Compatible |
| `engine/sem/java_ty.blood:199` | `JPool` | Added 9 defaulted fields (`hold`, `held`, `held_gen`, `mdesc_memo`, `desc_j_memo`, `erased_j_memo`, `gen`, `desc_memo`, `class_memo`) | Additive | None (0 literals) | None (0 literals) | Compatible |
| `engine/sem/java_over.blood:35` | `JArgs` | Added defaulted `pub targs: Vec<Ty> = []` | Additive | `gen/flow.blood:349` (`langserve.JArgs {}`) | `gen/flow.blood:389` (`langserve.JArgs {}`) | Compatible |
| `engine/sem/java_over.blood:38` | `JCand` | Added defaulted `pub fixed: bool = false` | Additive | None (0 literals) | None (0 literals) | Compatible |
| `engine/sem/java_over.blood:1700` | `Q.java_params_j` | Visibility `fn` → `pub fn` | Additive | None | None | Compatible |
| `engine/sem/java_attr.blood:6` | `JAttr` | Added 3 defaulted private fields (`capping`, `tys`, `sorts`); `JAttr.of` body refactored to `jattr_with` (same sig) | Additive | `cli/typed.blood:816,1282` (`JAttr.of`) | `cli/typed.blood:942,1449` (`JAttr.of`) | Compatible |
| `engine/sem/java_infer.blood:53` | `JInferred` | Added 2 defaulted private fields (`raws`, `var_busy`) | Additive | None (0 literals) | None (0 literals) | Compatible |
| `engine/syn/java_tree.blood:123` | `JTree` | Added defaulted `pub bad_soft: u32 = 0` | Additive | None (0 literals) | None (0 literals) | Compatible |
| `engine/idx/index.blood:97` | `Index` | Added defaulted `pub java_only_ext: bool = false` | Additive | None (0 literals) | None (0 literals) | Compatible |
| `engine/idx/jar.blood:5` | `Jar` | Added defaulted `pub sources: Vec<(u64, str, JarEntry)> = []` + 3 defaulted private fields (`cd`, `table`, `man`) | Additive | None (0 literals) | None (0 literals) | Compatible |
| `engine/idx/jar.blood:469` | `Image` | Added **non-defaulted private** `n: u64` | Internal/private | None (0 literals) | None (0 literals) | Compatible |
| `engine/idx/jdk.blood:73` | `JdkLayer` | Replaced private `tops: Map<u64, u64>` with `tops: ClassTable`; added defaulted `pub module_versions`, `pub infos` | Additive publicly | None (0 literals) | None (0 literals) | Compatible |
| `engine/idx/jdk.blood:161` | `ModuleFile` | Added 6 defaulted `pub` fields (`flags`, `version`, `passes`, `loose`, `exports_to`, `marked`) | Additive | None (0 literals) | None (0 literals) | Compatible |

Body-only updates to `@inline pub fn` with unchanged signatures: `Q.is_java` (`engine/sem/java_ex.blood`), `JPool.plain` (`engine/sem/java_ty.blood`), and `Ty.known` (`engine/sem/ty.blood`).

No `pub struct`, `pub enum`, `pub fn`, `pub const`, `pub type`, `pub effect`, or `pub trait` was removed or made private in `6bcdb06d..934a7d83`. No existing `pub enum` changed variants.

### 1.2 Wave 2b Additions Already Used by `redeye` (`a0924a4` and `557d4f1`)

Both `a0924a4` and `557d4f1` already reference Wave 2b symbols that are **missing from pinned `6bcdb06d`** and **present in `934a7d83`**:

| `langserve` symbol (`934a7d83`) | Defined at | `redeye` `a0924a4` sites | `redeye` `557d4f1` sites |
| --- | --- | --- | --- |
| `World.no_lombok` | `engine/sem/ty.blood:145` | `cli/typed.blood:839,992` | `cli/typed.blood:965,1118` |
| `JL_*` consts, `jl_bit`, `JLint`, `JLintFile`, `JLintMarks`, `JLintOrder`, `JLintStep`, `java_lint_marks`, `java_lint_join`, `Q.java_lint` | `engine/sem/java_lint.blood` | `cli/lint.blood:21-40,77-99,107,131,204-254`, `cli/typed.blood:1033,1114,1224,1236,1293,1301,1470,1527`, `cli/lint_tests.blood`, `cli/lint_preview_fix_tests.blood` | `cli/lint.blood:21-40,77-99,107,131,204-254`, `cli/typed.blood:1159,1249,1391,1403,1460,1470,1640,1697`, `cli/lint_tests.blood`, `cli/lint_preview_fix_tests.blood` |
| `ModuleOpts`, `ModuleDecl`, `resolve_modules` | `engine/java_modules.blood` | `cli/lint.blood:535-538,663,724`, `cli/typed.blood:1334,1341,1348,1370,1424`, `cli/lint_tests.blood:245` | `cli/lint.blood:531-534,659,720`, `cli/typed.blood:1504,1511,1518,1540,1594`, `cli/lint_tests.blood:245` |
| `JavaPlaces` | `engine/java_tree.blood` | `cli/typed.blood:1333,1423,1614,1640` | `cli/typed.blood:1503,1593,1803,1829` |
| `zip_read`, `zip_list`, `zip_holds` | `engine/idx/jar.blood` | `cli/processors.blood:136-538`, `cli/typed.blood:281,288` | `cli/processors.blood:136-538`, `cli/typed.blood:287,294` |
| `ClassFacts.has_hidden` | `engine/idx/class_facts.blood:175` | `gen/class.blood:919` | `gen/class.blood:984` |
| `JavaSession.indexed`, `.open_at`, `.check`, `.check_module`, `.load_more`, `.odd`, `.hides`, `.mentions`, `.replace` | `java_frontend/jdk.blood` | `cli/typed.blood:662,663,687,691,1430,1431,1459,1498,1513`, `cli/processors.blood:437,467,486,520` | `cli/typed.blood:783,795,813,817,1600,1601,1629,1668,1683`, `cli/processors.blood:437,467,486,520` |

Note on `63ba8eb` vs `934a7d83`: `63ba8eb` is **incompatible** with `934a7d83` because it calls `langserve.java_lint_order_unsure` (`cli/lint.blood:128`, `cli/typed.blood:1116,1531`) and initializes `JLintFile.early` (`cli/lint_tests.blood:30,295`). Neither exists in `934a7d83`.

---

## 2. Wave 4 (`934a7d83..4b925efd`) Public API Changes vs `redeye` (`557d4f1`, `63ba8eb`)

Scope: all non-test `.blood` files under `engine/` and `java_frontend/` (32 changed/added files).

### 2.1 Breaking / Modified / Removed / Visibility-Changed `pub` Declarations

| `langserve` location (`4b925efd`) | Symbol | Change from `934a7d83` | Break risk | `redeye` `557d4f1` sites | `redeye` `63ba8eb` sites | Impact |
| --- | --- | --- | --- | --- | --- | --- |
| `engine/syn/java_tree.blood:123` | `JTree.bad_soft` | **Removed** `pub bad_soft: u32 = 0` | Breaking for any reader/writer/literal naming `bad_soft` | None (0 hits) | None (0 hits) | Safe in `redeye` |
| `engine/idx/jar_cache.blood:10` | `JIDX_VERSION` | Const value `1` → `2` (cache format bump) | Cache invalidation only | None (0 hits) | None (0 hits) | Safe in `redeye` |
| `engine/idx/jar_cache.blood:20` | `JarCacheData` | Added defaulted `pub mod_info: Option<ModuleFile> = .None` | Additive | None (0 hits) | None (0 hits) | Safe in `redeye` |
| `engine/idx/jar.blood:5` | `Jar` | Added defaulted `pub mod_info: Option<ModuleFile> = .None` + private `mod_entry` | Additive | None (0 literals) | None (0 literals) | Safe in `redeye` |
| `engine/idx/class_facts.blood:52` | `ClassFacts` | Added defaulted private `classes: Vec<u32> = []` | Additive | None (0 literals) | None (0 literals) | Safe in `redeye` |
| `engine/idx/jdk.blood:71` | `JdkClass` | Added defaulted private `refs: Vec<u64> = []` | Additive | None (0 literals) | None (0 literals) | Safe in `redeye` |
| `engine/sem/java_lint.blood:62,71` | `JLintFile` | Added defaulted `pub early: Vec<(str, u32)> = []` | Breaking only against older `langserve` (like `934a7d83`) if a literal names `early`; omitting `early` in `4b925efd` uses default `[]` | `cli/lint.blood:107,119,254`; `cli/lint_tests.blood:30` (omits `early`); `cli/lint_preview_fix_tests.blood:10` (omits `early`); `cli/typed.blood:972,1407,1624` (`JLintFile {}`); `cli/typed_key_fix_tests.blood:31` (`JLintFile {}`) | `cli/lint.blood:115,127,255`; `cli/lint_tests.blood:30,295` (sets `early:`); `cli/lint_preview_fix_tests.blood:10` (omits `early`); `cli/typed.blood:846,1240,1454` (`JLintFile {}`); `cli/typed_key_fix_tests.blood:31` (`JLintFile {}`) | Compatible with `4b925efd` (both `557d4f1` and `63ba8eb`); `63ba8eb` requires `4b925efd` (or Wave 3+) |
| `engine/sem/java_lint.blood:77` | `JLintClass` | Added defaulted `pub member: bool = false` | Additive | None (0 hits) | None (0 hits) | Safe in `redeye` |
| `engine/sem/java_ty.blood:113,125` | `JavaImports` | Added **non-defaulted** `pub mod_names: Vec<str>` | Breaking for external `JavaImports { ... }` struct literals | None (0 hits) | None (0 hits) | Safe in `redeye` |
| `engine/sem/java_ty.blood:202,238` | `JPool` | Added defaulted `pub mod_pkgs_memo: Map<str, Vec<u32>> = Map.new()` | Additive | None (0 literals) | None (0 literals) | Safe in `redeye` |
| `engine/sem/ty.blood:134,172-187` | `World` | Added 7 defaulted `pub` fields (`modules`, `jar_modules`, `default_mods`, `java_full_of`, `track_wants`, `want_rounds`, `want_log`) | Additive | None (0 literals) | None (0 literals) | Safe in `redeye` |
| `engine/sem/java_decl.blood:4950,4978,5280` | `is_jdk_module`, `jd_module_name`, `jdk_module_with` | Visibility `fn` → `pub fn` | Additive | None | None | Safe in `redeye` |

No `pub` declaration was removed other than `JTree.bad_soft`. No `pub fn` signature or `needs` clause changed between `934a7d83` and `4b925efd`. No `JL_*` constant value changed.

### 2.2 Notable `4b925efd` Additions Referenced in `redeye`

| `langserve` symbol (`4b925efd`) | Signature & location | `redeye` `557d4f1` sites | `redeye` `63ba8eb` sites |
| --- | --- | --- | --- |
| `java_lint_order_unsure` | `pub fn java_lint_order_unsure(files: [(u32, JLintFile)], text: [(u32, Vec<u8>)]) -> str` (`engine/sem/java_lint.blood:357`) | Doc comment only (`cli/lint.blood:117`); uses local 1-arg `lint_order_unsure(files)` | Called at `cli/lint.blood:128`, `cli/typed.blood:1116` (`sources.view_of()`), `cli/typed.blood:1531` (`texts.view_of()`) — all match `[(u32, JLintFile)], [(u32, Vec<u8>)]` |
| `Workspace.java_class_name` | `pub fn Workspace.java_class_name(ws: Workspace, l: JdkLayer, s: JarShelf, k: u64) -> str` (`engine/java_session.blood:279`; originally added at `934a7d83:engine/java_session.blood:202`, internal `keys.len()` bug fixed in `0a0dc080`) | Doc comments only (`cli/recheck_trace.blood:7,14,172`, `cli/typed.blood:1341,1349`) | Doc comments only (`cli/recheck_trace.blood:7,14,172`) |
| `Workspace.java_want_report` | `pub fn Workspace.java_want_report(ws: Workspace, l: JdkLayer, s: JarShelf) -> Vec<(u32, str)>` (`engine/idx/shelf.blood:365`) | Doc comment only (`cli/want_trace.blood:4`) | None |

Other additive APIs introduced in `934a7d83..4b925efd` with zero `redeye` references: `ClassFacts.all_above`, `ClassFacts.sig_refs`, `JdkLayer.class_name`, `mod_graph.blood` (`ModImportRes`, `ModPkg`, `mod_reads_closure`, `resolve_mod_import`, `resolve_mod_imports`), `Workspace.class_key_name`, `java_full_classes`, `World.offer_jar_mod`, `World.retain_jdk_mods`, `Q.java_file_mod_name`, `Q.java_mod_map`, `JL_WHOLE`, `JL_MORE`, `Q.java_source_ty`, `Q.java_mod_pkgs`, `java_val_resolve.blood` (`VAL_*`, `Q.java_resolve_val_type`, `strip_top_capture`, `val_*`).

### 2.3 Full Symbol-Existence Cross-Check

All `langserve.*` and `java_frontend.*` symbol references in `redeye` (`a0924a4`, `557d4f1`, `63ba8eb`) resolve against `langserve` `4b925efd`. Against `934a7d83`, the only missing symbol across all three commits is `langserve.java_lint_order_unsure` in `63ba8eb`. (The non-`pub` namespace constant `langserve.JV_OBJECT` used at `gen/debug.blood:102` and `@inline pub fn` helpers `jl_bit`, `jref_key`, `pk` exist unchanged across `6bcdb06d`, `934a7d83`, and `4b925efd`.)
