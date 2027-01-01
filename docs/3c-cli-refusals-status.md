# 3C CLI Refusals Status Audit

Base commit: `055da52` (`fix(cli): unblock --module-version for release >= 9`).
Scope: `cli/lint.blood`, `cli/paths.blood`, `cli/typed.blood`, cross-checked against `gen/module.blood` and `langserve` (`fix/3c-paths-lint-ls` / `98ee8440` + `2313c241`, identical on `fix/3c-on-wave2` `b4c84499` for `java_modules.blood`, `java_tree.blood`, `java_lint.blood`). Note: `cli/package.blood` in this branch currently pins `langserve` `6bcdb06d`, before `98ee8440`/`2313c241` were merged.

Blood was **not** compiled or executed during this audit (pure-authoring pass).

## Summary Table

| Flag / Case | Classification | Where Checked | Proof / Reason |
|---|---|---|---|
| `--module-version` (release ≥ 9, plain version) | **STALE (fixed)** *(in `055da52`)* | `cli/lint.blood:525`, `cli/paths.blood:255` | `compile_modular` (`cli/typed.blood:1388`) appends `("", own_version)` to `build.gen.modules`; `gen/module.blood:124-126` emits `module_version_index`. Non-plain versions still refuse (`cli/typed.blood:1595-1596`). |
| `-Xprefer:source` / `-Xprefer:newer` on **modular** release ≥ 9 | **STALE (fixed)** *(this branch)* | `cli/paths.blood:259-277` | Parsed in `cli/paths.blood:124` and `cli/lint.blood:436-440`; allowed by `harmless()` via `is_module_inline_flag()` (`cli/typed.blood:153`, `cli/lint.blood:388`); forwarded as `prefer_source: plan.prefer_source` to `langserve.JavaPlaces` (`cli/typed.blood:1614,1640`) and consumed by `JavaTree.settle`/`takes_over` (`langserve` `engine/java_tree.blood:73,77,143-144`; jar timestamp comparisons set `t.odd` and refuse cleanly at `cli/typed.blood:1459`). |
| `-Xprefer:` on **non-modular** builds | **STILL UNIMPLEMENTED** | `cli/paths.blood:259-277` | Non-modular `compile_typed()` (`cli/typed.blood:1663`) uses `Workspace.for_shelf` and ignores `plan.prefer_source` completely. `-p` alone and `--module-version` alone also stay refused because `compile_typed_request` (`cli/typed.blood:1627`) does not enter `compile_modular` for them. |
| `-Xprefer:` on release < 9 / invalid value | **MUST KEEP (JLS/javac)** | `cli/paths.blood:261`, `cli/command_line.blood:63`, `cli/lint.blood:436-440` | Invalid values fail `parse_flags` and `extract_module_plan` (`error: invalid flag: ...`). |
| `multi-module --patch-module` (`p.patches.len() > 1`) | **STILL UNIMPLEMENTED** | `cli/lint.blood:563` | `langserve.ModuleOpts` (`engine/java_modules.blood:15-16`) only stores a single `patch: str` and `patch_dirs: Vec<str>`. `resolve_modules` only resolves one patched module. |
| `--patch-module` with `--module-source-path` | **STILL UNIMPLEMENTED** | `cli/typed.blood:1598` | `module_resolve_single_sources` (`cli/lint.blood:637`) requires `module-info.java`, conflicting with `compile_modular` (`cli/typed.blood:1357`). |
| `--patch-module` source outside `patch_dirs` | **STILL UNIMPLEMENTED** | `cli/lint.blood:568-575` | Single-patch mode assumes all compiled sources belong to the patched module directories. |
| `--patch-module` with `module-info.java` / automatic module | **MUST KEEP (JLS/javac)** | `cli/typed.blood:1357`, `langserve` `engine/java_modules.blood:231` | Cannot patch a module's declaration or an automatic module natively. |
| `--add-opens` | **STILL UNIMPLEMENTED** | `cli/paths.blood:258`, `cli/typed.blood:141-157,1550` | With `options` lint on, `javac 24` emits `warning: [options] --add-opens has no effect at compile time` (`cli/paths.blood:211-215`), which `compile_typed_request:1550` refuses. Even with `-nowarn`/`-Xlint:-options`, `options_lint()` (`cli/paths.blood:161-165`) ignores flag order (e.g. `-Xlint:-options,options`) and target < 9 / `--release` behavior is unverified against `javac 24`. |
| `--default-module-for-created-files` | **STILL UNIMPLEMENTED** | `cli/paths.blood:258`, `cli/typed.blood:141-157` | In `PATH_FLAGS` (`cli/paths.blood:54`) and `takes_value` (`cli/flags.blood:308`), but discarded (`_ => {}`) in `path_opts`, absent from `ModulePlan` and `langserve`. Applies to annotation-processor-created files. |
| `--system <jdk>` (no `--release`, source ≥ 9, value ≠ `""`/`"none"`) | **Already allowed** | `cli/paths.blood:253`, `cli/typed.blood:145-148,1569-1574` | Opens `$home/release` and checks `compared(sys_ver)`. |
| `--system none` | **STILL UNIMPLEMENTED** | `cli/paths.blood:253`, `cli/typed.blood:145-148` | No empty system-modules layer in `compile_typed_request`; `javac 24` fails with exit 1. |
| `--system ""` / missing path / uncompared `sys_ver` | **MUST KEEP (JLS/javac)** | `cli/typed.blood:145-148,1571-1573` | `at_dir(dir, "")` would read `$dir/release` instead of failing like `javac`. |
| `--system` with `--release` or target < 9 | **MUST KEEP (JLS/javac)** | `cli/paths.blood:174-178,207` | Fatal `javac` option error (exit 2). |
| `-Xlint` native set (`dep-ann`, `strictfp`, `synchronization`, `removal`, `deprecation`, `unchecked`, `rawtypes`) + always-on `JL_INTERNAL`/`JL_INEXACT` | **Already allowed** | `cli/lint.blood:27-41,99` | Implemented in `langserve` `2313c241` (`engine/sem/java_lint.blood`). |
| `-Xlint` other 29 categories (incl. `-Xlint:all`) | **STILL UNIMPLEMENTED** | `cli/lint.blood:93-98` | Not implemented in `langserve` `2313c241` / `work/wave2` (10 categories—`cast`, `dangling-doc-comments`, `divzero`, `empty`, `fallthrough`, `finally`, `lossy-conversions`, `overrides`, `serial`, `static`—exist only in unported WIP commit `d38182b4` on `origin/work/java-lint`; see `langserve` `docs/3c-java-lint-audit.md`). |
| `-Xlint:all` with `-Xlint:none` | **STILL UNIMPLEMENTED** | `cli/lint.blood:84` | Exact mandatory-category interaction deferred to `javac`. |
| `-Xmaxwarns 0` / non-`u64` | **STILL UNIMPLEMENTED** | `cli/lint.blood:59-62` | `lint_text` clips when `told >= ask.max`, so `0` would suppress all warnings instead of matching `javac`'s meaning. |
| `--upgrade-module-path` | **STILL UNIMPLEMENTED** | `cli/paths.blood:258` | Parsed in `PathOpts.upgrade`, not wired into `ModulePlan`, `langserve.ModuleOpts`, or `JdkLayer`. Fatal with `--release` or target < 9 (**MUST KEEP (JLS/javac)**). |
| `--processor-module-path` (with processors enabled) | **STILL UNIMPLEMENTED** | `cli/paths.blood:254` | Already allowed when `opts.proc_mode is .None`; modular processor loading is absent from `processing()`. |
| `--add-exports` with `--release` | **MUST KEEP (JLS/javac)** | `cli/lint.blood:554` | `--release` uses `lib/ct.sym` stubs (`sig = true` in `langserve` `engine/idx/jdk.blood:219,243`), which omit unexported internal APIs. |
| `--add-modules ALL-SYSTEM` / `ALL-DEFAULT` / non-dotted | **STILL UNIMPLEMENTED** | `cli/lint.blood:541`, `langserve` `engine/java_modules.blood:262` | Only `ALL-MODULE-PATH` and dotted names are resolved natively. |
| Incubating modules | **STILL UNIMPLEMENTED** | `cli/typed.blood:1378-1384` | Warning text for incubating modules not matched natively. |
| `--add-reads` for non-compiled module | **STILL UNIMPLEMENTED** | `langserve` `engine/java_modules.blood:295` | Only `--add-reads` targeting the single compiled named module is modeled. |
| `--limit-modules` with automatic module | **STILL UNIMPLEMENTED** | `langserve` `engine/java_modules.blood:254` | Explicitly refused by `link_modules`. |
| Multi-module `--module-source-path` (multiple modules, braces, `m=dir`, multiple `*`, symlinks, mixed explicit sources) | **STILL UNIMPLEMENTED** | `cli/lint.blood:599-656`, `cli/typed.blood:1603` | Only plain or single-`*` spec with `-m <one-module>` and no explicit sources resolves natively. |
| Non-plain `--module-version` (`module_plain_version == "?"`) | **MUST KEEP (JLS/javac)** | `cli/typed.blood:1595-1596`, `cli/lint.blood:581-596` | Full `ModuleDescriptor.Version` grammar and error wording are left to `javac`. |
| Module flags on release < 9 | **MUST KEEP (JLS/javac)** | `cli/lint.blood:502-504,524-527`, `cli/paths.blood:205,250-257` | Modules require Java 9+ (JLS 7.7, JVMS 4.7.25, `gen/module.blood:56`). |
| Legacy JRE path flags (`--boot-class-path`, `-Xbootclasspath*`, `-extdirs`, `-endorseddirs`, `-profile`) | **STILL UNIMPLEMENTED** / **MUST KEEP (JLS/javac)** | `cli/paths.blood:204,258` | Fatal on target ≥ 9; unported on target 8 (`compile_typed` only uses `ct.sym`/`lib/modules`). |
| `paths_refused()` (pre-modular helper) | **MUST KEEP (compat)** | `cli/paths.blood:235-245` | Intentionally retained for pre-`compile_modular` callers and regression tests (`cli/lint_tests.blood`, `cli/paths_edge_tests.blood`, `cli/flags_3c3d_edge_tests.blood`); `typed_options_refused` calls `paths_refused_for_typed()`. |

## Additional Observations (No Behavior Change Made)

- **`langserve.ModuleOpts.is_empty()` ignores `path`** (`engine/java_modules.blood:21`): `-p mods A.java` without `module-info.java` or other module flags does not enter `compile_modular` at `cli/typed.blood:1627`. Our modular `-Xprefer:` gate intentionally excludes `--module-path` so it matches `compile_typed_request`.
- **`JL_PREVIEW` is listed in `lint_default()` / `lint_native()`** (`cli/lint.blood:32,37`) even though `langserve` `engine/sem/java_lint.blood` has no emission logic for `JL_PREVIEW`; currently masked because `--enable-preview` is refused by `harmless()` (`cli/typed.blood:141-157`).
- **`options_lint()` ignores flag order** (`cli/paths.blood:161-165`): `-Xlint:-options,options` or `-Xlint:none -Xlint:options` returns `false`.
- **`--system ""` asymmetry**: `paths_refused_for_typed` (`cli/paths.blood:253`) only rejects `p.system == .Some("none")`, relying on `harmless()` (`cli/typed.blood:145-148`) to reject `""`.
