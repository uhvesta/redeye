# §3C.2–§3C.4 Flags, Modules, Releases 8–16, and `-Xlint` Integration Plan

Read-only inventory and integration plan covering `REMAINING.md` §3C.2, §3C.3, and §3C.4 across both `redeye` and `langserve`.

> Note: All branch states, file lists, and conflict results below are derived from read-only `git log`, `git show --stat`, `git diff`, and `git merge-tree --write-tree` inspection. None of the unmerged `fix/3c*` or `fix/3f*` branches below has been compiled or tested against the merged tree yet; verification steps are listed at the end.

---

## 1. Baseline & Branch Landscape

### Baseline refs

| Repo | Ref | Tip | Notes |
|---|---|---|---|
| `redeye` | `work/merge` | `c483b53` | Pins `langserve` and `java_frontend` at `16c67e0e` in `cli/package.blood` and `gen/package.blood`. Already contains `6e3626b` (§3C.1 minimal JDK 17–25 version predicates) and `d56b19b` (Linux `/usr/lib/jvm/*` discovery + `-implicit:none`/`-implicit:class` forwarding). |
| `redeye` | `work/wave2` | *(absent)* | No `work/wave2` branch exists in `redeye`. |
| `langserve` | `work/java-merge` | `6bcdb06d` | Older baseline (572/572 Java tests). |
| `langserve` | `work/wave2` | `f0f64aa5` | Active Wave 2 integration branch. Includes `19d5691f` (`fix/3e-ls-module-versions-fix`) and `88377eb5` (`fix/3e-ls-jdk-cache-modver`), which add `JdkLayer.module_versions` and JDK cache format v3 (`all_modules`). |

### Unmerged §3C (and source WIP) branches

#### `redeye`

| Branch | Tip | Base (`merge-base` w/ `work/merge`) | Scope |
|---|---|---|---|
| `fix/3c2-switches-8-16` | `da3af47` | `3a1420a` | §3C.2: lowers `compared()` in `cli/typed.blood` from `17..=25` to `8..=25`; gates pre-Java-9 `first`-on-stack concat (`gen/box.blood`), `var` in enhanced-for vs lambda params (`gen/level.blood`), and switch expressions before major 58 (`gen/switch.blood`); adds `gen/legacy_release_tests.blood` (587 lines). |
| `fix/3c1b-jdk-diff-cases` | `4505e85` | `3a1420a` | Stacks on `da3af47`. Adds JDK 17/21/24/25 parity fixtures under `tools/parity_cases/jdk_versions/`, `gen/jdk_diff_tests.blood`, and version-gate fixes in `gen/{class,expr,gen,local,pattern,versions}.blood`. |
| `fix/3c1c-jdk-notes` | `cfc9ab2` | `3a1420a` | Stacks on `4505e85`. Adds `docs/jdk-version-diffs.md` and `elif c.group == "jdk_versions": pass` in `tools/parity.py`. |
| `fix/3c1c-jdk-notes-edge-tests` | `9690d79` | `3a1420a` | Stacks on `cfc9ab2`. Adds `gen/jdk_versions_edge_tests.blood` (650 lines). **Tip of the §3C.1b/§3C.1c/§3C.2 stack.** |
| `fix/3c3-options` | `d7a8ce9` | `3a1420a` | §3C.3: ports clean pieces from `origin/wip/options-1..3` onto `16c67e0e`-compatible tree: `cli/command_line.blood`, `cli/launch.blood`, `cli/charsets.blood`, `cli/charset_tables.blood`, `cli/paths.blood`, `gen/header.blood`, `gen/module.blood` (`--module-version`), `cli/flags.blood`, `cli/main.blood`, `cli/typed.blood`, `cli/worker_loop.blood`, `ap/helper_java.blood`, `ap/live.blood`, `tools/CharsetTables.java`, `tools/flags_test.py`, `cli/options_tests.blood`. |
| `fix/3c-paths-edge-tests` | `fbb775c` | `3a1420a` | Stacks on `d7a8ce9` (sibling of `3c3c`). Adds `cli/paths_edge_tests.blood` (326 lines). |
| `fix/3c3c-flags-tests` | `f0b01c1` | `3a1420a` | Stacks on `d7a8ce9`. Fixes `parse_flags` fault precedence and `tokenize_argfile` edge cases in `cli/flags.blood`; adds `cli/flags_edge_tests.blood` and `docs/flags-audit.md`. |
| `fix/3c3d-flags-fixes` | `cf18a5a` | `3a1420a` | Stacks on `f0b01c1`. Adds `--full-version`/`-fullversion`, 6 JDK 24 `-Xlint` keys (`dangling-doc-comments`, `incubating`, `lossy-conversions`, `output-file-clash`, `this-escape`, `restricted`) in `cli/command_line.blood`, and rejects empty `--limit-modules` in `cli/paths.blood`. |
| `fix/3c3d-flags-edge-tests` | `9bc3cd1` | `3a1420a` | Stacks on `cf18a5a`. Adds `cli/flags_3c3d_edge_tests.blood` (547 lines). **Tip of the §3C.3c/§3C.3d stack.** |
| `fix/3c4-lint-paths` | `e04e9e6` | `c483b53` | §3C.4 + §3C.3b: adds `cli/lint.blood` (780 lines, `mod_*`-prefixed to avoid symbol collisions with `cli/paths.blood`), `cli/lint_tests.blood` (292 lines), and wires lint + single-module `--module-source-path` / `resolve_modules` into `cli/typed.blood` (targeting `langserve` `98ee8440` + `2313c241`, while keeping `package.blood` pinned at `16c67e0e`). |
| `fix/3c4-lint-paths-tests` | `5be9020` | `c483b53` | Stacks on `e04e9e6` (sibling of `fix/3c-lint-preview-fix`). Adds `cli/lint_paths_edge_tests.blood` (645 lines). |
| `fix/3c-lint-preview-fix` | `d06abf6` | `c483b53` | Stacks on `e04e9e6`. Adds `JL_PREVIEW` "additional uses" note wording and CRLF midpoint fix in `lint_one` (`cli/lint.blood`), plus `cli/lint_preview_fix_tests.blood` (159 lines). |
| `origin/wip/options-1` | `7d53cfd` | `b154208` | Source WIP tree 1. Unported leftovers: `cli/package_info.blood` (110 lines), `cli/preview.blood` (116 lines), `cli/preview_api.blood` (19 lines), `cli/command_line_tests.blood` (83 lines), `gen/pattern.blood` (6 lines). |
| `origin/wip/options-2` | `9b2a0c3` | `b154208` | Source WIP tree 2. Early `cli/lint.blood` (149 lines, superseded by `fix/3c4-lint-paths` 780 lines) plus stale reverts/churn across `classfile/method*.blood` and 12 `gen/*.blood` files. **Do not merge directly.** |
| `origin/wip/options-3` | `8ecc3f7` | `b154208` | Source WIP tree 3. Unported leftovers: `cli/star.blood` (71 lines), `cli/paths_tests.blood` (68 lines), and full `module_opts` wiring in `cli/typed.blood`. |

Relevant overlapping `fix/3f*` branches in `redeye`:
- `fix/3f-ap-helper-opts-fix` (`31261b4`, based on `c483b53`): helper JVM protocol hardening, arch-digit fix, JDK 8–25 two-arg option classification in `ap/helper_java.blood` and `ap/live.blood`.
- `fix/3f-cli-diag-implicit-fixes` (`a05805d`, based on `c483b53`): `combine_helper_output` for `--one-shot` stdout in `ap/live.blood`, `is_valid_diag_limit` for `-Xmaxerrs`/`-Xmaxwarns` in `cli/typed.blood`, `docs/cli-diag-audit.md`.
- `fix/3f4-diag-notes` (`61825b6`, based on `c483b53`): native diagnostic formatting + sub-notes in `cli/diag.blood`, edits to `cli/{main,typed,worker_loop}.blood`.
- `fix/3f-hardening` (`86e7070`): adds `elif c.group == "extremes": pass` in `tools/parity.py` (collides with `fix/3c1c-jdk-notes`).

#### `langserve`

| Branch | Tip | In `work/java-merge`? | In `work/wave2`? | Scope |
|---|---|---|---|---|
| `origin/work/java-paths` | `1dc95429` | No (mb `7539eb51`) | No | Source WIP for module graph, source/class path tree, star-import precedence, `META-INF/MANIFEST.MF` `Class-Path` expansion (`add_named`), and unordered-jar duplicate tracking (`unordered`/`double`). |
| `origin/work/java-lint` | `d38182b4` | No (mb `938df3af`) | No | Source WIP for lint warnings. Contains 3 extra files **not** ported to `fix/3c-paths-lint-ls`: `engine/sem/java_lint_begin.blood` (176 lines), `engine/sem/java_lint_class.blood` (291 lines), `engine/sem/java_lint_more.blood` (212 lines), plus `java_lint_order_unsure` and `JLintFile.early` / `JLintClass.member`. |
| `fix/3c-paths-lint-ls` | `2313c241` | No (mb `16c67e0e`) | No | Clean 2-commit port: `98ee8440` (modules, `java_tree`, star-import precedence; 7 tests in `java_modules_tests.blood`) + `2313c241` (deprecation, removal, dep-ann, unchecked, rawtypes, inexact, strictfp, synchronization, proprietary internal; 20 tests in `java_lint_tests.blood`). |
| `fix/3c-paths-lint-ls-edge-tests` | `ed286556` | No (mb `16c67e0e`) | No | Stacks on `2313c241`. Adds `engine/spec/java_paths_lint_edge_tests.blood` (696 lines). |
| `fix/3c-release-gate-ls` | `2367cd65` | No (mb `736296a4`) | No | Enforces Java 8–25 `--release` feature and restricted-name gates in `engine/sem/java_check.blood` and `engine/sem/java_decl.blood` (companion to §3C.2). |
| `fix/3c-release-gate-edge-tests` | `e464faaa` | No (mb `736296a4`) | No | Stacks on `2367cd65`. Adds `engine/spec/java_release_gate_edge_tests.blood` (437 lines). |

*(Note: `fix/3e-ls-module-versions-fix` (`19d5691f`), `fix/3e-ls-jdk-cache-modver` (`88377eb5`), and `fix/3e-ls-proj-edge-tests` (`869c5aee`) are already merged in `work/wave2`.)*

---

## 2. Item-by-Item Status Matrix (§3C.2–§3C.4)

Legend:
- **Fixed (branch)**: implemented on an unmerged `fix/3c*` branch (unverified on merged tree).
- **Partial**: parsed/validated or partly wired, with specific native gaps remaining.
- **Fallback**: intentionally delegates to helper/reference compiler (or refused natively).
- **Missing**: not yet implemented on any `fix/3c*` branch.

| Section | Item | `work/merge` (`c483b53`) | `langserve` `work/wave2` (`f0f64aa5`) | Unmerged `fix/3c*` / `wip/*` Status | Still Missing / Deferred |
|---|---|---|---|---|---|
| §3C.2 | **Releases 8–16 switch code & admission** | Refused (`compared()` is `17..=25` in `cli/typed.blood:78`; 100% fallback in `parity.py` for 8–16) | Missing feature/restricted-name gates for 8–16 | **Fixed (branch)**: `redeye` `fix/3c2-switches-8-16` (`da3af47`) opens `compared()` to `8..=25` and adds 8–16 guards in `gen/{box,level,switch}.blood` + `gen/legacy_release_tests.blood`. `langserve` `fix/3c-release-gate-ls` (`2367cd65`) adds Java 8–25 `--release` feature & restricted-name gates (clean merge into `work/wave2`). | Run `parity.py` across releases 8–16 (CLI + worker) after merge; confirm no bytecode diffs or false-accepts on 8–16 switch/enum/string/concat cases. |
| §3C.3 | **`-version` / `--version` / `-fullversion` / `--full-version`** | Prints `redeye $VERSION` on stdout (`cli/main.blood:521-524`), exit 0; `--full-version` not handled | N/A | **Fixed (branch)**: `fix/3c3-options` (`d7a8ce9`) maps `-version`/`--version` to `StepKind.Show("--version")` (deduped, `-Xstdout`-redirected, distinct from `--redeye-version`). `fix/3c3d-flags-fixes` (`cf18a5a`) adds `-fullversion`/`--full-version`, rejects `=val`/`:val` (exit 2), drops from `part_flags()`. | Live verification via `tools/flags_test.py`. |
| §3C.3 | **`--patch-module`** | Recognized in `takes_value` (`cli/flags.blood:279`); refused natively | No patch graph in `work/wave2` (`origin/work/java-paths` has `JavaPlaces.patch`) | **Partial**: `fix/3c3-options` parses, checks duplicate module & empty `a=`, resolves path in `ap/helper_java.blood`, marks `opaque = true`, and refuses natively in `paths_refused()`. `fix/3c4-lint-paths` refuses `--patch-module` + `--module-source-path`. `langserve` `98ee8440` adds `JavaPlaces.patch` support. | Wire `PathOpts.patches` through `redeye` `compile_modular_with` / `JavaPlaces.patch` (including multi-module `--patch-module` + `--module-source-path`). |
| §3C.3 | **`-J`** | Not stripped or forwarded; treated as extra/unknown flag | N/A | **Fixed (branch, launcher)**: `fix/3c3-options` strips `-J*` in `cli/launch.blood` into `opts.jvm`. Idle `-Xmx>=512m` stays native; non-idle (e.g. `-J-Dfoo=bar`) falls back; forwards `-J*` to helper JVM when `.packs()` is true. | Verify `@argfile` rejection of `-J*` (`invalid flag`) and helper JVM forwarding on live JDK. |
| §3C.3 | **`--source-path` / `-sourcepath`** | Allowed in `harmless()` (`cli/typed.blood:87`); `typed_files_refused()` refuses un-named `.java` files and symlinks (`:105-116`) | No `JavaTree` in `work/wave2` | **Fixed (branch)**: `fix/3c3-options` adds `path_opts()`, `--source-path=...` accepted / `-sourcepath=...` rejected, native `paths_refused()` allowed. `langserve` `98ee8440` adds `JavaTree` source/class path tree and star-import precedence (with `Jar.sources`). | End-to-end multi-file source-path loading once `langserve` `98ee8440` is pinned; verify `-implicit:none` interaction with source-path files. |
| §3C.3 | **Modules (`--module-path`, `--module-source-path`, `-m`/`--module`, `--module-version`, `--add-*`, `--limit-modules`, `--upgrade-module-path`, `--processor-module-path`)** | Only `--module-path` parsed into `opts.module_path`; others in `takes_value`; refused (`cli/typed.blood:124`) | `work/wave2` has `ModuleFile` basic fields + `JdkLayer.module_versions` (cache v3), **no** `resolve_modules` / `java_view` | **Partial**: `fix/3c3-options` parses/validates all module flags, emits `--module-version` in `gen/module.blood`, rejects empty `--add-modules` (and `fix/3c3d-flags-fixes` rejects empty `--limit-modules`), emits `--add-opens` no-effect warning, checks `<mod>/<pkg>=<other>` and `<mod>=<other>`. `fix/3c4-lint-paths` adds `ModulePlan` + `compile_modular` via `langserve.resolve_modules`, refusing multi-module `--module-source-path`, incubating modules, `--patch-module`+`--module-source-path`, and `--module-version` (until merged with `gen/module.blood`). `langserve` `98ee8440` provides `ModuleOpts`/`resolve_modules`/`java_view` (`engine/java_modules.blood`). | **Missing**: multi-module `--module-source-path` compilation; incubating module resolution; removing `--module-version` refusal once `gen/module.blood` is merged; `JavaTree.add_named` manifest `Class-Path` expansion and `unordered`/`double` jar duplicate tracking (still only in `origin/work/java-paths`). |
| §3C.3 | **`-h` (JNI headers)** | Allowed in `harmless()` (`cli/typed.blood:87`); checked via `headers` flag (`:564`) | N/A | **Fixed (branch)**: `fix/3c3-options` adds `gen/header.blood` (205 lines), rejects regular-file `-h` target (`not a directory`, exit 2), rejects `-h=...`, allows natively in `paths_refused()`. | Live parity check of emitted `.h` files against JDK output (including `c_name` edge cases tested in `fix/3c3d-flags-edge-tests`). |
| §3C.3 | **`--system`** | In `takes_value` (`cli/flags.blood:278`); refused natively | Basic `JdkLayer.gather` | **Partial**: `fix/3c3-options` allows `--system <jdk>` natively when `--release` is unset, `source >= 9`, and value != `"none"`; checks `--release` conflict. | `--system none` and `source < 9` still fall back (reference compiler fails exit 1 on `--system none`, exit 2 on missing path). |
| §3C.3 | **Adjacent flags (`-encoding`, `-Xstdout`, `@argfile`, `-g:`, `-A`, `-proc:*`, `-implicit:*`, `-Xmaxerrs`/`-Xmaxwarns`, `--enable-preview`, `-Xpkginfo:`, `cli/star.blood`)** | UTF-8 only; `-implicit:none/class` forwarded; `-Xmaxerrs`/`-Xmaxwarns` accept any `.Some(_)` | N/A | **Partial**: `fix/3c3-options` adds `cli/charsets.blood` + `charset_tables.blood` (single-byte, UTF-8, UTF-16), `-Xstdout` redirection, `argfile_words`, `-Akey=val` validation, `-g:` handling. `fix/3c3c-flags-tests` fixes `parse_flags` fault precedence and `tokenize_argfile` (`\f`, `#\r`, line continuations). `fix/3f-cli-diag-implicit-fixes` adds `is_valid_diag_limit` for `-Xmaxerrs`/`-Xmaxwarns`. | **Still open / unported**: (1) `-g:,` / `-g:,,,` return `.Unknown` instead of accepting; (2) `-Akey=`, `-Akey==val`, `-Akey=a b` fall back; (3) non-UTF-8/16 charsets (e.g. GBK) fall back; (4) `tokenize_argfile` unclosed quote across newline & `@file` as option value in both tokenizers; (5) **unported from `wip/options-1`/`-3`**: `cli/package_info.blood` (`-Xpkginfo:`), `cli/preview.blood` + `cli/preview_api.blood` (`--enable-preview`), `cli/star.blood`, `gen/pattern.blood` (6 lines), `cli/command_line_tests.blood`, `cli/paths_tests.blood`; (6) `cli/typed.blood` in `fix/3c3-options` allows any `.Some(_)` for `-Xmaxerrs`/`-Xmaxwarns` — keep `is_valid_diag_limit` from `fix/3f-cli-diag-implicit-fixes` or decide policy matching reference compiler (which accepts `0`/`-1`/non-numeric). |
| §3C.4 | **Warnings, `-Xlint`, and `-Werror`** | Parsed into `opts.xlint`/`opts.werror`; forwarded to helper; refused natively (`cli/typed.blood:127-129`) | No `java_lint*.blood` in `work/wave2` | **Partial (core ported)**: `langserve` `fix/3c-paths-lint-ls` (`2313c241`) ports `deprecation`, `removal`, `dep-ann`, `unchecked`, `rawtypes`, `inexact`, `strictfp`, `synchronization`, and proprietary internal warnings (with `java_infer.blood` `raws` tracking). `redeye` `fix/3c4-lint-paths` (`e04e9e6`) adds `cli/lint.blood` (formatting, UTF-16 caret, `Note:`, `-Xmaxwarns`, `-Werror`, local `lint_order_unsure`), and `fix/3c-lint-preview-fix` (`d06abf6`) fixes `JL_PREVIEW` note wording and CRLF midpoint. `fix/3c3d-flags-fixes` adds the 6 JDK 24 keys to `LINT_KEYS`. | **Missing (still only in `origin/work/java-lint`)**: `engine/sem/java_lint_begin.blood` (inherited/override deprecation & unchecked return checks), `engine/sem/java_lint_class.blood` (`overrides`, `serial`, `dangling-doc-comments`), `engine/sem/java_lint_more.blood` (`static`, `divzero`, `empty`, `fallthrough`, `finally`, `lossy-conversions`, `cast`), plus `java_lint_order_unsure`, `JLintFile.early` (cross-file final-field/enum-constant trigger order), and `JLintClass.member` / `later` class-end ordering. Also still unimplemented: remaining `-Xlint` keys (`auxiliaryclass`, `classfile`, `exports`, `incubating`, `missing-explicit-ctor`, `module`, `opens`, `output-file-clash`, `overloads`, `path`, `processing`, `requires-automatic`, `requires-transitive-automatic`, `restricted`, `text-blocks`, `this-escape`, `try`, `varargs`, `preview` emission). |

---

## 3. Verified Conflict Matrix (`git merge-tree --write-tree`)

### `redeye`

| Pair | Result | Conflicting Files |
|---|---|---|
| `work/merge` + `fix/3c2-switches-8-16` | **CLEAN** | — |
| `work/merge` + `fix/3c1c-jdk-notes-edge-tests` | **CLEAN** | — |
| `work/merge` + `fix/3c3-options` | **CLEAN** | — |
| `work/merge` + `fix/3c3d-flags-edge-tests` | **CLEAN** | — |
| `work/merge` + `fix/3c4-lint-paths` | **CLEAN** | — |
| `work/merge` + `fix/3c-lint-preview-fix` | **CLEAN** | — |
| `fix/3c1c-jdk-notes-edge-tests` + `fix/3c3d-flags-edge-tests` | **CLEAN** | — |
| `fix/3c1c-jdk-notes-edge-tests` + `fix/3c-lint-preview-fix` | **CLEAN** | — |
| `fix/3c3d-flags-edge-tests` + `fix/3c-paths-edge-tests` | **CLEAN** | — |
| `fix/3c4-lint-paths-tests` + `fix/3c-lint-preview-fix` | **CLEAN** | — |
| `fix/3c3d-flags-edge-tests` + `fix/3f-cli-diag-implicit-fixes` | **CLEAN** | — |
| `fix/3c3d-flags-edge-tests` + `fix/3c-lint-preview-fix` | **CONFLICT (4)** | `cli/cli_tests.blood`, `cli/main.blood`, `cli/typed.blood`, `cli/worker_loop.blood` |
| `fix/3c3d-flags-edge-tests` + `fix/3f-ap-helper-opts-fix` | **CONFLICT (2)** | `ap/helper_java.blood`, `ap/live.blood` |
| `fix/3c3d-flags-edge-tests` + `fix/3f4-diag-notes` | **CONFLICT (3)** | `cli/main.blood`, `cli/typed.blood`, `cli/worker_loop.blood` |
| `fix/3c-lint-preview-fix` + `fix/3f-cli-diag-implicit-fixes` | **CONFLICT (1)** | `cli/typed.blood` |
| `fix/3c-lint-preview-fix` + `fix/3f4-diag-notes` | **CONFLICT (3)** | `cli/main.blood`, `cli/typed.blood`, `cli/worker_loop.blood` |
| `fix/3c1c-jdk-notes-edge-tests` + `fix/3f-hardening` | **CONFLICT (1)** | `tools/parity.py` (combine `c.group in ("extremes", "jdk_versions")`) |
| `work/merge` + `origin/wip/options-1` | **CONFLICT (5)** | `ap/live.blood`, `cli/flags.blood`, `cli/main.blood`, `cli/typed.blood`, `gen/pattern.blood` *(superseded by `fix/3c3-options`)* |
| `work/merge` + `origin/wip/options-2` | **CONFLICT (9)** | `ap/ap_tests.blood`, `ap/live.blood`, `classfile/method.blood`, `cli/typed.blood`, `gen/{expr,lambda,pattern,stmt,switch}.blood` *(superseded + contains reverts — skip)* |
| `work/merge` + `origin/wip/options-3` | **CONFLICT (1)** | `cli/typed.blood` *(mostly superseded by `fix/3c3-options` + `fix/3c4-lint-paths`)* |

*(Note: `cli/lint.blood` and `cli/paths.blood` are file-disjoint, and `cli/lint.blood` intentionally prefixes private helpers with `mod_*` to avoid symbol collisions with `cli/paths.blood`.)*

### `langserve`

| Pair | Result | Conflicting Files |
|---|---|---|
| `work/java-merge` + `origin/work/java-paths` | **CLEAN** | — |
| `work/java-merge` + `origin/work/java-lint` | **CONFLICT (1)** | `engine/idx/class_facts.blood` |
| `work/wave2` + `fix/3c-release-gate-ls` | **CLEAN** | — |
| `work/wave2` + `fix/3c-release-gate-edge-tests` | **CLEAN** | — |
| `fix/3c-paths-lint-ls-edge-tests` + `fix/3c-release-gate-edge-tests` | **CLEAN** | — |
| `work/wave2` + `fix/3c-paths-lint-ls` | **CONFLICT (4)** | `engine/idx/jar.blood`, `engine/idx/jdk.blood`, `engine/sem/java.blood`, `engine/sem/java_infer.blood` |
| `work/wave2` + `fix/3c-paths-lint-ls-edge-tests` | **CONFLICT (4)** | Same 4 files as above |
| `work/wave2` + `origin/work/java-paths` | **CONFLICT (3)** | `engine/idx/jar.blood`, `engine/idx/jdk.blood`, `engine/sem/java.blood` |
| `work/wave2` + `origin/work/java-lint` | **CONFLICT (2)** | `engine/idx/class_facts.blood`, `engine/sem/java_infer.blood` |
| `fix/3c-paths-lint-ls` + `origin/work/java-paths` | **CONFLICT (3)** | Add/add: `engine/java_modules_tests.blood`, `engine/java_tree.blood`; content: `java_frontend/jdk.blood` |
| `fix/3c-paths-lint-ls` + `origin/work/java-lint` | **CONFLICT (5)** | Content: `engine/idx/class_facts.blood`, `java_frontend/jdk.blood`; add/add: `engine/sem/java_lint{,_show,_unch}.blood` |

Key conflict notes in `langserve`:
1. **`engine/idx/jdk.blood`**: `work/wave2` already merged `19d5691f` + `88377eb5` (`JdkLayer.module_versions`, cache format v3, `all_modules`), while `fix/3c-paths-lint-ls` adds `JdkLayer.infos` and extends `ModuleFile` with `{passes, loose, exports_to, version, marked}`. Keep **both** `module_versions` (cache v3) and the new `ModuleFile` fields + `infos`.
2. **`engine/idx/jar.blood`**: `work/wave2` updated jar loading (`d9664a8e`); `fix/3c-paths-lint-ls` adds `Jar.sources`, `Jar.man`, `Jar.manifest`, `Jar.entry`, and `JF_SAFE` in `mark_of`. Preserve both sets of edits.
3. **`engine/sem/java.blood`**: `fix/3c-paths-lint-ls` adds `java_view` visibility gating in `java_find` and star-import `SOURCE_JAR` deferral in `java_name_in`; `work/wave2` changed import/obscuring logic (`b384b81b`, `3a46a6df`). Keep `work/wave2` import rules and wrap only the `java_view`/star-source guards.
4. **`engine/sem/java_infer.blood`**: `fix/3c-paths-lint-ls` only adds 6 lines (`JInf.raws`, `JInferred.raws`, and two `.push`/`.insert` sites). Trivially reapply on top of `work/wave2`'s inference fixes (`c31f6f36`, `cac10205`).

---

## 4. Minimal Ordered Steps to Finish §3C After Wave 2/3 Lands

### Phase 1: `langserve` (land first, then bump pin in `redeye`)

1. **Merge `fix/3c-release-gate-edge-tests` (`e464faaa`)** into `work/wave2` — already clean; brings `2367cd65` + 437-line edge test suite for Java 8–25 `--release` feature and restricted-name gates.
2. **Merge `fix/3c-paths-lint-ls-edge-tests` (`ed286556`)** into `work/wave2` — resolve the 4 conflicts above (`engine/idx/{jar,jdk}.blood`, `engine/sem/{java,java_infer}.blood`), taking care **not** to drop `JdkLayer.module_versions` / cache v3 from `88377eb5`. Run `langserve` Java tests and ensure green.
3. *(Optional, post-Wave-3 if full `-Xlint` parity is desired)* **Port remaining `origin/work/java-lint` & `origin/work/java-paths` deltas**:
   - `engine/sem/java_lint_{begin,class,more}.blood` (679 lines total) + `java_lint_order_unsure` / `JLintFile.early` / `JLintClass.member` / `later` — **do not** merge `origin/work/java-lint` directly (5 add/add + content conflicts).
   - `JavaTree.add_named` manifest `Class-Path` expansion and `unordered`/`double` duplicate-jar tracking from `origin/work/java-paths`.

### Phase 2: `redeye` (in order, one merge per step)

1. **Merge `fix/3c1c-jdk-notes-edge-tests` (`9690d79`)** into `work/merge` (brings `fix/3c2-switches-8-16` `da3af47` + `4505e85` + `cfc9ab2` + `9690d79`).
   - If `fix/3f-hardening` is already merged, combine `tools/parity.py` into `elif c.group in ("extremes", "jdk_versions"): pass`.
   - Build and run unit tests + `parity.py` across releases 8–25 (CLI & worker) to verify §3C.2 switch lowering and 8–16 parity.
2. **Merge `fix/3c3d-flags-edge-tests` (`9bc3cd1`)** (brings `fix/3c3-options` `d7a8ce9` + `fix/3c3c-flags-tests` `f0b01c1` + `fix/3c3d-flags-fixes` `cf18a5a` + `9bc3cd1`), followed by **`fix/3c-paths-edge-tests` (`fbb775c`)** (clean).
   - If `fix/3f-ap-helper-opts-fix` (`31261b4`) is already merged, resolve `ap/helper_java.blood` and `ap/live.blood` by keeping `31261b4`'s protocol hardening, arch-digit fix, and JDK 8–25 two-arg table alongside `3c3-options`'s path resolution and `-J` forwarding.
   - If `fix/3f-cli-diag-implicit-fixes` (`a05805d`) is already merged, note it merges cleanly with `3c3d`; double-check `is_valid_diag_limit` policy for `-Xmaxerrs`/`-Xmaxwarns`.
   - Run `blood test` and `tools/flags_test.py` on live JDK 24 for `-version`, `--full-version`, `-J`, `--source-path`, `-h`, `--system`, `-encoding`, `-Xstdout`, and `@argfile`.
3. **Bump `langserve` / `java_frontend` pin** in `cli/package.blood` and `gen/package.blood` (and `package.lock`) to the Phase 1 tip containing `98ee8440`, `2313c241`, and `2367cd65`.
4. **Merge `fix/3c-lint-preview-fix` (`d06abf6`)** and **`fix/3c4-lint-paths-tests` (`5be9020`)** (clean with each other; brings `fix/3c4-lint-paths` `e04e9e6`).
   - Resolve the 4-file conflict with `fix/3c3d-flags-edge-tests` (`cli/{cli_tests,main,typed,worker_loop}.blood`), keeping:
     - `TypedOutcome.Classes(classes, headers)`, `TypedOutcome.Failed`, and `TypedOutcome.Fatal`.
     - `fix/3c3-options`'s `command_line.blood` / `launch.blood` CLI path, `-h` headers, `-encoding` decoding, and `gen/header.blood`.
     - `fix/3c4-lint-paths`'s `LintAsk`/`JLintFile` threading, `compile_modular`, and `has_module_source_mode` guard.
   - Remove the temporary `--module-version` refusal in `module_flags_refused()` (`cli/lint.blood:523-526`), since `gen/module.blood` from `fix/3c3-options` is now present.
   - If `fix/3f4-diag-notes` (`61825b6`) is merged in the same wave, reconcile `cli/{main,typed,worker_loop}.blood` once to combine native error formatting (`cli/diag.blood`) with native warning formatting (`cli/lint.blood`).
   - Run `blood test` (confirm second run `executed=0`), `tools/oracle.py`, `tools/parity.py` (8–25, CLI + worker), and `tools/flags_test.py`.

### Phase 3: Small clean follow-ups to close the remaining §3C gaps

1. **Flag edge-case fixes from `docs/flags-audit.md`**: accept `-g:,` / `-g:,,,`, accept `-Akey=` / `-Akey==val` / `-Akey=a b`, fix `tokenize_argfile` unclosed quotes at newline, and stop expanding `@file` when it is an option value (e.g., `-cp @af2`).
2. **Module & path completions**: wire `PathOpts.patches` into `JavaPlaces.patch` (`--patch-module` natively); support multi-module `--module-source-path`, incubating modules, and `--system none` parity.
3. **Selective cherry-pick of unported `wip/options-1`/`-3` helpers** (only after Phase 2 is green — never merge `wip/options-2`): `cli/package_info.blood` (`-Xpkginfo:`), `cli/preview.blood` + `cli/preview_api.blood` (`--enable-preview`), `cli/star.blood`, and the 6-line `gen/pattern.blood` change (verify against `work/merge`'s existing §3A.2 pattern-switch fixes first).
4. **Full `-Xlint` coverage**: wire `langserve` Phase 1 step 3 (`java_lint_{begin,class,more}.blood`, `java_lint_order_unsure`, `JLintFile.early`) and remove the local `lint_order_unsure` workaround in `cli/lint.blood`.
5. **Drop-in build verification**: run Maven and Gradle builds (and 185-repo corpus `rd.py`) once flags + modules + lints are green, unblocking `REMAINING.md` §3D.3.
