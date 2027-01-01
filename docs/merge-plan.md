# Wave 2 + Wave 3 Octopus Merge Plan

Read-only merge-conflict plan produced using `git log`, `git diff --stat`, `git merge-base`, and in-memory 3-argument `git merge-tree` across `uhvesta/langserve` (integration base `work/java-merge` at `6bcdb06d`) and `uhvesta/redeye` (integration base `work/merge` at `c483b53a`).

> **Note on active branches:** Branch tips were captured during analysis. Three branches advanced while inspecting and are recorded at their newer tips below:
> - `uhvesta/langserve`: `fix/3e3-ls-scaling2` (`4fd4213c` → `fbabedac`)
> - `uhvesta/redeye`: `fix/3c1b-jdk-diff-cases` (`da3af47` → `4505e85`)
> - `uhvesta/redeye`: `fix/3c3c-flags-tests` (`d7a8ce9` → `f0b01c1`)
>
> Re-verify `git rev-parse --short <branch>` before executing Wave 2/3 if any agent commits further work.

---

## 1. `uhvesta/langserve` Inventory & Conflict Matrix

Integration base: `work/java-merge` (`6bcdb06d`, 7 commits ahead of `16c67e0e`, 1 commit ahead of `736296a4`).
`736296a4..work/java-merge` touches 5 files: `engine/sem/java_ex.blood`, `engine/sem/java_over.blood`, `engine/spec/java_3a_fixes4_tests.blood`, `engine/spec/java_3a_log4j2_tests.blood`, `engine/spec/java_attr_tests.blood`.

### 1.1 Branch Inventory

| Branch | Tip SHA | Merge Base | Commits | Files | Status | Exact Files Touched |
|---|---|---|---:|---:|---|---|
| `fix/3b1-lombok-ls` | `a51fab24` | `16c67e0e` (-7) | 1 | 5 | Active | `engine/idx/jar.blood`, `engine/sem/java.blood`, `engine/sem/java_relate_tests.blood`, `engine/sem/ty.blood`, `java_frontend/jdk.blood` |
| `fix/3b3-cast-anno-ls` | `94132663` | `16c67e0e` (-7) | 1 | 2 | Active | `engine/sem/java_ex.blood`, `engine/spec/java_cast_anno_tests.blood` (A) |
| `fix/3c-paths-lint-ls` | `2313c241` | `16c67e0e` (-7) | 2 | 18 | Active | `engine/idx/class_facts.blood`, `engine/idx/jar.blood`, `engine/idx/jdk.blood`, `engine/java_modules.blood` (A), `engine/java_modules_tests.blood` (A), `engine/java_session.blood`, `engine/java_tree.blood` (A), `engine/sem/java.blood`, `engine/sem/java_decl.blood`, `engine/sem/java_infer.blood`, `engine/sem/java_lint.blood` (A), `engine/sem/java_lint_raw.blood` (A), `engine/sem/java_lint_show.blood` (A), `engine/sem/java_lint_unch.blood` (A), `engine/sem/ty.blood`, `engine/spec/java_lint_tests.blood` (A), `java_frontend/jdk.blood`, `java_frontend/lib.blood` |
| `fix/3c-release-gate-ls` | `2367cd65` | `736296a4` (-1) | 1 | 3 | Active | `engine/sem/java_check.blood`, `engine/sem/java_decl.blood`, `engine/spec/java_release_gates_tests.blood` (A) |
| `fix/3e1-repeat-ls` | `72c1ed50` | `736296a4` (-1) | 1 | 6 | Active | `engine/idx/class_facts.blood`, `engine/idx/jdk.blood`, `engine/idx/shelf.blood`, `engine/java_session.blood`, `engine/sem/ty.blood`, `engine/spec/java_repeat_perf_tests.blood` (A) |
| `fix/3e2-perf-ls` | `77862a85` | `736296a4` (-1) | 1 | 20 | Active | `engine/api.blood`, `engine/idx/class_facts.blood`, `engine/sem/ask.blood`, `engine/sem/ask_tests.blood` (A), `engine/sem/expr.blood`, `engine/sem/java.blood`, `engine/sem/java_attr.blood`, `engine/sem/java_decl.blood`, `engine/sem/java_ex.blood`, `engine/sem/java_flow.blood`, `engine/sem/java_infer.blood`, `engine/sem/java_over.blood`, `engine/sem/java_throw.blood`, `engine/sem/java_ty.blood`, `engine/sem/rust_expr.blood`, `engine/sem/scope.blood`, `engine/sem/ty.blood`, `engine/syn/java_tree.blood`, `engine/syn/lex.blood`, `engine/syn/parser.blood` |
| `fix/3e1-pf-repeat-safe` | `983c3a2d` | `736296a4` (-1) | 1 | 3 | Active | `engine/sem/java_attr.blood`, `engine/sem/java_ty.blood`, `engine/spec/java_memo_soundness_tests.blood` (A) |
| `fix/3e4-pf-reader-ls` | `8b189fe0` | `736296a4` (-1) | 1 | 6 | Active | `docs/pf-reader-audit.md` (A), `engine/idx/class_direct.blood` (A), `engine/idx/class_direct_tests.blood` (A), `engine/idx/class_facts.blood`, `engine/idx/jar.blood`, `engine/idx/jdk.blood` |
| `fix/3e4-lazy-zip-ls` | `04a03581` | `6bcdb06d` (0) | 1 | 4 | Active | `engine/idx/jar.blood`, `engine/idx/jar_lazy_tests.blood` (A), `engine/idx/jdk.blood`, `engine/idx/shelf.blood` |
| `fix/3e3-ls-scaling` | `4fd4213c` | `6bcdb06d` (0) | 1 | 5 | **SUPERSEDED** by `fix/3e3-ls-scaling2` | `docs/java-scaling-audit.md` (A), `engine/sem/java.blood`, `engine/sem/java_infer.blood`, `engine/sem/java_over.blood`, `engine/spec/java_scaling_tests.blood` (A) |
| `fix/3e3-ls-scaling2` | `fbabedac` | `6bcdb06d` (0) | 2 | 7 | Active (tip moved from `4fd4213c`) | Above 5 files + `engine/sem/java_attr.blood`, `engine/spec/java_scaling2_tests.blood` (A) |

**Supersession in `langserve`:**
- `fix/3e3-ls-scaling` (`4fd4213c`) is a strict ancestor of `fix/3e3-ls-scaling2` (`fbabedac`) — merge only `fix/3e3-ls-scaling2`.

### 1.2 Exact Pairwise Conflicts (`git merge-tree`)

Out of 10 canonical leaf branches, 12 pairwise combinations conflict (20 overlapping pairs merge cleanly):

| Pair | Conflicting File(s) & Hunks | Exact Conflict / Resolution |
|---|---|---|
| `work/java-merge` × `fix/3b3-cast-anno-ls` | `engine/sem/java_ex.blood` (1) | Same `java_cast` annotation loop modified in `work/java-merge` (`16c67e0e..736296a4`) and `3b3-cast-anno-ls`. Keep `k + 1 < e && is_punct(toks[k], AT)` with `toks[k + 1].kind != T_IDENT` guard and `first + 1 >= e \|\| toks[first].kind != T_IDENT` check. (This single hunk is why `3b3-cast-anno-ls` also shows 1 hunk vs every branch forked at `736296a4`/`6bcdb06d`: `3c-release-gate-ls`, `3e1-repeat-ls`, `3e2-perf-ls`, `3e1-pf-repeat-safe`, `3e4-pf-reader-ls`, `3e4-lazy-zip-ls`, `3e3-ls-scaling2`.) |
| `fix/3b3-cast-anno-ls` × `fix/3e2-perf-ls` | `engine/sem/java_ex.blood` (1) | Same hunk as `work/java-merge × fix/3b3-cast-anno-ls`. Resolve once when merging `3b3-cast-anno-ls` onto `work/java-merge`. |
| `fix/3b1-lombok-ls` × `fix/3c-paths-lint-ls` | `engine/idx/jar.blood` (1), `java_frontend/jdk.blood` (2) | `jar.blood`: keep both `pub fn zip_holds(...)` (`3b1-lombok-ls`) and `fn Jar.manifest(...)` (`3c-paths-lint-ls`). `jdk.blood`: keep `3c-paths-lint-ls`'s `open_at`/`start`/`settle`/`check_module`/`load_more`, and add `lombok: bool = true` parameter to `JavaSession.open_with` (passing it to `for_java` / `for_java_tree` or `start`). |
| `fix/3c-paths-lint-ls` × `fix/3e1-repeat-ls` | `engine/java_session.blood` (1), `engine/sem/ty.blood` (1) | `java_session.blood`: keep `w.java_full_of.get_view(id)` push into `ks` **before** the `for k in ks` loop that checks `SOURCE_JAR` and `w.java_hidden(k)`. `ty.blood`: keep both `pub java_view: Option<ModuleView> = .None` and `java_full_of` / `track_wants` / `want_rounds` / `want_log`. |
| `fix/3c-paths-lint-ls` × `fix/3e4-lazy-zip-ls` | `engine/idx/jar.blood` (2) | Hunk 1: preserve `name_bytes` lazy indexing AND `.java` source entry branch (`j.sources.push(...)`). Hunk 2: keep lazy `j.entry(name)` / `j.bytes_of(fd, e, name.len())` AND expose `fn Jar.entry(j: Jar, e: JarEntry)` (renamed if needed to avoid clashing with `Jar.entry(name)`) so `Jar.manifest` still reads manifest bytes. |
| `fix/3e2-perf-ls` × `fix/3e4-pf-reader-ls` | `engine/idx/class_facts.blood` (1) | Keep `3e4-pf-reader-ls`'s zero-allocation bounds-checked `ClassFacts.has_hidden(t, sym, name: [u8], desc: [u8])` (or retain `eq_bytes_str` helper if still called elsewhere). |
| `fix/3e4-pf-reader-ls` × `fix/3e4-lazy-zip-ls` | `engine/idx/jar.blood` (1) | Inside `while k < out.len()`: keep `3e4-pf-reader-ls`'s `scan_class_refs(out[k].1.view_of())` (or fold into `unit_kids`) together with `3e4-lazy-zip-ls`'s single-fd `j.entry(m)` / `j.bytes_of(fd, e, m.len())`. |

**Semantic watchpoint (clean textual merge, verify by test):**
- `engine/idx/shelf.blood`: `fix/3e1-repeat-ls` adds `pub fn Workspace.class_key_name(...)` (used by `want_log` and `java_repeat_perf_tests.blood`); `fix/3e4-lazy-zip-ls` also edits `shelf.blood` cleanly at disjoint lines. Verify `class_key_name` still compiles against lazy `JarShelf` fields after Wave 2C.

**Clean overlapping files in `langserve` (zero conflict hunks):**
- `engine/sem/java_decl.blood`: `3c-paths-lint-ls`, `3c-release-gate-ls`, `3e2-perf-ls`
- `engine/sem/java_attr.blood`: `3e2-perf-ls`, `3e1-pf-repeat-safe`, `3e3-ls-scaling2`
- `engine/sem/java_ty.blood`: `3e2-perf-ls`, `3e1-pf-repeat-safe`
- `engine/sem/java.blood`: `3b1-lombok-ls`, `3c-paths-lint-ls`, `3e2-perf-ls`, `3e3-ls-scaling2`
- `engine/sem/java_infer.blood`: `3c-paths-lint-ls`, `3e2-perf-ls`, `3e3-ls-scaling2`
- `engine/sem/java_over.blood`: `3e2-perf-ls`, `3e3-ls-scaling2`
- `engine/idx/jdk.blood`: `3c-paths-lint-ls`, `3e1-repeat-ls`, `3e4-pf-reader-ls`, `3e4-lazy-zip-ls`

---

## 2. `uhvesta/redeye` Inventory, Supersession & Conflict Matrix

Integration base: `work/merge` (`c483b53a`, 1 commit ahead of `3a1420a1`).
`3a1420a1..work/merge` only touches 25 files under `tools/corpus/gcj/*` and `tools/corpus/val_round2.tsv` — zero conflicts with any feature branch based on `3a1420a1`.

### 2.1 Supersession & Identical-Tip Graph

```mermaid
flowchart TD
    B3L["fix/3b-lombok-processors (06a1110)"] --> B31["fix/3b1-lombok-fixes = fix/3b1-lombok-corpus-audit (6bbfb33)"]
    B3L --> B32["fix/3b2-ap-gating-audit (426a130)"]
    B33G["fix/3b3-generator (960472b)"] --> B33S["fix/3b3-serial-bridge (6645119)"]
    B34P["fix/3b4-parity-refusals (79c2478)"] --> B34M["fix/3b4-more (9bff0f3)"]
    B35["fix/3b5-diags (caa49e5)"] --> F34W["fix/3f4-diag-wording (35ebe00)"] --> F34N["fix/3f4-diag-notes (61825b6)"]
    C32["fix/3c2-switches-8-16 (da3af47)"] --> C31B["fix/3c1b-jdk-diff-cases (4505e85)"]
    C33["fix/3c3-options (d7a8ce9)"] --> C33C["fix/3c3c-flags-tests (f0b01c1)"]
    E35A["fix/3e5-errorprone-audit (fd552fe)"] --> E351["fix/3e5-ep-tier1 (7682ad3)"] --> E351B["fix/3e5-ep-tier1b = fix/3e5-ep-tier1c (f3b0bf9)"]
    F3H["fix/3f-hardening (86e7070)"] --> F35["fix/3f5-extremes-more (84a544d)"]
    F3H --> G3E["fix/3g-emit-cleanup (e2a196e)"]
```

**Note on sibling leaves (both must be merged — zero conflict between siblings):**
- `fix/3b1-lombok-fixes` + `fix/3b2-ap-gating-audit` share parent `fix/3b-lombok-processors` (`06a1110`). Merging both pulls `3b-lombok-processors` cleanly with no extra conflicts.
- `fix/3f5-extremes-more` + `fix/3g-emit-cleanup` share parent `fix/3f-hardening` (`86e7070`). Merging both pulls `3f-hardening` cleanly (`3f5` adds 10 extreme tests; `3g` deletes 7 legacy `emit/*.blood` files and updates 5 package/worker files).

**Empty / base-equivalent branches (skip):**
- `fix/val-playbook` (`c483b53`) — 0 commits ahead of `work/merge`.
- `fix/val3-corpus` (`c483b53`) — 0 commits ahead of `work/merge`.
- `fix/3c1-jdk-matrix-doc` (`c483b53`) — carries this `docs/merge-plan.md` once committed.

### 2.2 Complete Branch Inventory

| Branch | Tip SHA | Merge Base | Commits | Files | Disposition |
|---|---|---|---:|---:|---|
| `fix/3b-lombok-processors` | `06a1110` | `3a1420a1` | 1 | 13 | Superseded by `3b1-lombok-fixes` & `3b2-ap-gating-audit` |
| `fix/3b1-lombok-corpus-audit` | `6bbfb33` | `3a1420a1` | 2 | 14 | Identical tip to `fix/3b1-lombok-fixes` (skip duplicate) |
| `fix/3b1-lombok-fixes` | `6bbfb33` | `3a1420a1` | 2 | 14 | **Merge (Wave 3B)** — sibling of `3b2-ap-gating-audit` |
| `fix/3b2-ap-gating-audit` | `426a130` | `3a1420a1` | 2 | 15 | **Merge (Wave 3B)** — adds `ap/ap_gating_tests.blood`, `docs/ap-gating-audit.md` |
| `fix/3b3-generator` | `960472b` | `3a1420a1` | 1 | 18 | Superseded by `fix/3b3-serial-bridge` |
| `fix/3b3-serial-bridge` | `6645119` | `3a1420a1` | 2 | 19 | **Merge (Wave 3A)** — serializable lambdas, intersection casts, JDK 25 flexible ctors |
| `fix/3b4-parity-refusals` | `79c2478` | `3a1420a1` | 1 | 3 | Superseded by `fix/3b4-more` |
| `fix/3b4-more` | `9bff0f3` | `3a1420a1` | 2 | 7 | **Merge (Wave 2B)** — altMetafactory bridges, unnamed/multi-pattern switches |
| `fix/3b5-diags` | `caa49e5` | `c483b53a` | 1 | 5 | Superseded by `fix/3f4-diag-wording` → `fix/3f4-diag-notes` |
| `fix/3c1-jdk-matrix-doc` | `c483b53` | `c483b53a` | 0 | 0 | Target branch for `docs/merge-plan.md` |
| `fix/3c2-switches-8-16` | `da3af47` | `3a1420a1` | 1 | 5 | Superseded by `fix/3c1b-jdk-diff-cases` |
| `fix/3c1b-jdk-diff-cases` | `4505e85` | `3a1420a1` | 2 | 29 | **Merge (Wave 2B)** — Java 8–25 gates + JDK 17/21/24/25 matrix |
| `fix/3c3-options` | `d7a8ce9` | `3a1420a1` | 1 | 18 | Superseded by `fix/3c3c-flags-tests` |
| `fix/3c3c-flags-tests` | `f0b01c1` | `3a1420a1` | 2 | 20 | **Merge (Wave 3B)** — javac flags, charsets, paths, JNI headers, `docs/flags-audit.md` |
| `fix/3c4-lint-paths` | `e04e9e6` | `c483b53a` | 1 | 7 | **Merge (Wave 3B)** — `-Xlint`/`-Werror`, module-path wiring |
| `fix/3d-bazel-worker` | `bba8fb2` | `3a1420a1` | 1 | 20 | **Merge (Wave 2B)** — JavaBuilder worker + multi-JDK LRU eviction |
| `fix/3e-blood-fast-notes` | `08b02a7` | `c483b53a` | 1 | 1 | **Merge (Wave 2A)** — `docs/blood-fast.md` |
| `fix/3e-perf-rd` | `c6dd2bf` | `c483b53a` | 1 | 29 | **Merge (Wave 3A)** — safe perf optimizations (`gen/words.blood`, caches, etc.) |
| `fix/3e1-want-trace` | `8ee5d74` | `c483b53a` | 1 | 3 | **Merge (Wave 2A)** — `cli/want_trace*.blood`, `tools/corpus/scale_bench.py` |
| `fix/3e4-pf-start-audit` | `58fc700` | `c483b53a` | 1 | 11 | **Merge (Wave 2A)** — `docs/startup-perf-plan.md`, `tools/corpus/gcj/*` |
| `fix/3e5-errorprone-audit` | `fd552fe` | `c483b53a` | 1 | 3 | Superseded by `fix/3e5-ep-tier1` → `fix/3e5-ep-tier1b` |
| `fix/3e5-ep-tier1` | `7682ad3` | `c483b53a` | 2 | 5 | Superseded by `fix/3e5-ep-tier1b` |
| `fix/3e5-ep-tier1c` | `f3b0bf9` | `c483b53a` | 3 | 7 | Identical tip to `fix/3e5-ep-tier1b` (skip duplicate) |
| `fix/3e5-ep-tier1b` | `f3b0bf9` | `c483b53a` | 3 | 7 | **Merge (Wave 2A)** — standalone Tier 1 AST Error Prone checks (batches A + B) |
| `fix/3f-hardening` | `86e7070` | `c483b53a` | 1 | 29 | Superseded by `fix/3f5-extremes-more` & `fix/3g-emit-cleanup` |
| `fix/3f1-platform-paths` | `35f0eba` | `c483b53a` | 1 | 2 | **Merge (Wave 2A)** — `cli/platform.blood`, `cli/platform_tests.blood` |
| `fix/3f2-compiler-api` | `704f476` | `c483b53a` | 1 | 3 | **Merge (Wave 2A)** — `cli/plugin_guard*.blood`, `docs/compiler-api.md` |
| `fix/3f4-diag-wording` | `35ebe00` | `c483b53a` | 2 | 6 | Superseded by `fix/3f4-diag-notes` |
| `fix/3f4-diag-notes` | `61825b6` | `c483b53a` | 3 | 6 | **Merge (Wave 2B)** — `NativeDiag` sub-notes + `D_WARN` guard + wording audit |
| `fix/3f5-extremes-more` | `84a544d` | `c483b53a` | 2 | 39 | **Merge (Wave 3A)** — sibling of `3g-emit-cleanup`; 19 extreme parity cases |
| `fix/3f6-ci-release` | `a84c978` | `c483b53a` | 1 | 3 | **Merge (Wave 2A)** — `docs/release-ci.md`, `tools/ci/section4_smoke.sh`, `tools/corpus/summary.py` |
| `fix/3g-emit-cleanup` | `e2a196e` | `c483b53a` | 2 | 40 | **Merge (Wave 3A)** — deletes 7 legacy `emit/*.blood`, updates 5 pkg/worker files |
| `fix/3g-emit-tests-port` | `97f2907` | `c483b53a` | 1 | 2 | **Merge (Wave 2A)** — `gen/emit_migrated_tests.blood`, `LongBit63Literals.java` |
| `fix/fuzz-verify` | `e7f91c2` | `c483b53a` | 1 | 3 | **Merge (Wave 2A)** — `tools/harness/{fuzz,mutate_neg,verify_classes}.py` |
| `fix/junit-ap` | `31af018` | `c483b53a` | 2 | 3 | **Merge (Wave 2A)** — `tools/harness/{ap_parity,build_dropin}.py`, `tools/oss_junit_test.py` |
| `fix/val-edge-cases` | `bbad250` | `c483b53a` | 1 | 20 | **Merge (Wave 2A)** — 20 new `tools/parity_cases/**` files |

*Note on `emit/*` in `fix/3g-emit-cleanup`:* Classic `git merge-tree` prints `removed in local` / `added in remote` entries for the 7 deleted `emit/*.blood` files (`bytecode`, `emit_tests`, `incremental`, `jparse`, `jparse_modern_tests`, `lib`, `package`) against every other branch even when those branches did not touch `emit/`. None of the other active branches modify any file under `emit/`, so the deletion itself is **zero-conflict** once merged.

### 2.3 Canonical Leaf Conflict Counts (`redeye`, excluding pure `emit/` deletions)

36 conflicting pairs across 23 canonical leaf branches (11 Wave 2A branches have **zero** conflicts with any branch):

| Pair | Conflicting Files (Hunk Count) |
|---|---|
| `3b1-lombok-fixes` × `3b3-serial-bridge` | `gen/gen.blood` (3) |
| `3b1-lombok-fixes` × `3c3c-flags-tests` | `cli/cli_tests.blood` (1), `cli/flags.blood` (1), `cli/main.blood` (2), `cli/typed.blood` (4) |
| `3b1-lombok-fixes` × `3c4-lint-paths` | `cli/main.blood` (1), `cli/typed.blood` (7) |
| `3b1-lombok-fixes` × `3d-bazel-worker` | `cli/typed.blood` (4) |
| `3b1-lombok-fixes` × `3e-perf-rd` | `cli/main.blood` (1), `cli/typed.blood` (2), `gen/gen.blood` (3) |
| `3b1-lombok-fixes` × `3f4-diag-notes` | `cli/main.blood` (1) |
| `3b1-lombok-fixes` × `3f5-extremes-more` | `cli/typed.blood` (2), `cli/worker_loop.blood` (1), `gen/gen.blood` (1) |
| `3b1-lombok-fixes` × `3g-emit-cleanup` | `cli/typed.blood` (2), `cli/worker_loop.blood` (1), `gen/gen.blood` (1) |
| `3b2-ap-gating-audit` × same 8 branches | Identical to `3b1-lombok-fixes` (shared parent `3b-lombok-processors`) |
| `3b3-serial-bridge` × `3b4-more` | `gen/lambda.blood` (1) |
| `3b3-serial-bridge` × `3e-perf-rd` | `gen/anno.blood` (1), `gen/expr.blood` (3), `gen/gen.blood` (3), `gen/lambda.blood` (3) |
| `3b3-serial-bridge` × `3f5-extremes-more` | `gen/anno.blood` (1), `gen/gen.blood` (2) |
| `3b3-serial-bridge` × `3g-emit-cleanup` | `gen/anno.blood` (1), `gen/gen.blood` (2) |
| `3b4-more` × `3e-perf-rd` | `gen/expr.blood` (1) |
| `3c1b-jdk-diff-cases` × `3e-perf-rd` | `gen/level.blood` (1) |
| `3c3c-flags-tests` × `3c4-lint-paths` | `cli/cli_tests.blood` (1), `cli/main.blood` (1), `cli/typed.blood` (16), `cli/worker_loop.blood` (1) |
| `3c3c-flags-tests` × `3d-bazel-worker` | `cli/typed.blood` (3) |
| `3c3c-flags-tests` × `3e-perf-rd` | `cli/flags.blood` (1), `cli/main.blood` (2) |
| `3c3c-flags-tests` × `3f4-diag-notes` | `cli/main.blood` (2), `cli/typed.blood` (5), `cli/worker_loop.blood` (1) |
| `3c3c-flags-tests` × `3f5-extremes-more` | `cli/flags.blood` (1), `cli/main.blood` (2), `cli/typed.blood` (2), `gen/module.blood` (1) |
| `3c3c-flags-tests` × `3g-emit-cleanup` | `cli/flags.blood` (1), `cli/main.blood` (2), `cli/typed.blood` (2), `cli/worker_loop.blood` (1), `gen/module.blood` (1) |
| `3c4-lint-paths` × `3d-bazel-worker` | `cli/typed.blood` (7) |
| `3c4-lint-paths` × `3e-perf-rd` | `cli/typed.blood` (1) |
| `3c4-lint-paths` × `3f4-diag-notes` | `cli/main.blood` (1), `cli/typed.blood` (8), `cli/worker_loop.blood` (1) |
| `3c4-lint-paths` × `3f5-extremes-more` | `cli/typed.blood` (1) |
| `3c4-lint-paths` × `3g-emit-cleanup` | `cli/typed.blood` (1) |
| `3d-bazel-worker` × `3e-perf-rd` | `cli/main.blood` (1), `cli/typed.blood` (3) |
| `3e-perf-rd` × `3f5-extremes-more` | `classfile/cp.blood` (1), `gen/gen.blood` (1), `gen/module.blood` (1) |
| `3e-perf-rd` × `3g-emit-cleanup` | `classfile/cp.blood` (1), `cli/worker_loop.blood` (2), `gen/gen.blood` (1), `gen/module.blood` (1) |

### 2.4 Critical Manual & Semantic Conflict Resolutions (`redeye`)

1. **`jdk_version < 22u16` vs `compared(release)` `8u16..=25u16` (`cli/typed.blood`)**
   - `fix/3b1-lombok-fixes:cli/typed.blood:128` adds: `if jdk_version < 22u16 { return .Some("the javac of JDK $jdk_version has not been matched yet") }`.
   - `fix/3c1b-jdk-diff-cases:cli/typed.blood:78` widens: `fn compared(release: u16) -> bool { release >= 8u16 && release <= 25u16 }` (all other branches still have `17u16..=25u16`).
   - Note that `work/merge` and all other branches also carry `if jdk_version < 23u16 && opts.classpath.len() > 0 && !(opts.proc_mode is .None)` for annotation processor discovery.
   - **Resolution:** Keep `compared(release)` as `8u16..=25u16` from `3c1b-jdk-diff-cases`; drop or scope the `jdk_version < 22u16` guard from `3b1-lombok-fixes` strictly to Lombok / AP paths (consistent with `3b1-lombok-fixes`'s `jdk_version < 23u16` AP check at line 157).

2. **`TypedOutcome.Classes(classes, headers, said)` (`cli/typed.blood:7`)**
   - `work/merge` (and `3b1`, `3d`, `3e-perf-rd`, `3f5`, `3f4-diag-notes`): `Classes(Vec<(str, Vec<u8>)>)`.
   - `fix/3c3c-flags-tests`: `Classes(Vec<(str, Vec<u8>)>, Vec<(str, Vec<u8>)>)` (`classes, headers`).
   - `fix/3c4-lint-paths`: `Classes(Vec<(str, Vec<u8>)>, str)` (`classes, said`).
   - **Resolution:** Unify to 3-tuple `Classes(Vec<(str, Vec<u8>)>, Vec<(str, Vec<u8>)>, str)` (`classes, headers, said`). Also retain:
     - `Failed(Vec<(str, Vec<u8>)>, str)` from `3c4-lint-paths` (`-Werror`).
     - `Fatal(str)` from `3c3c-flags-tests` (exit code 2).
     - `Rejected(Vec<NativeDiag>)` from `3f4-diag-notes` (sure-error rejection).
     - Union `TypedFile` fields: `{ error, why, classes, headers, wants, shape, diags, broken, found }`.
   - Update all `TypedOutcome.Classes` producers/matchers in `cli/typed.blood`, `cli/main.blood`, `cli/worker_loop.blood`, `cli/javabuilder.blood` (`3d-bazel-worker`), and `cli/cli_tests.blood`.

3. **`gen/serial.blood` vs `gen/lambda.blood` (`3b3-serial-bridge` × `3b4-more`)**
   - Textual conflict: 1 hunk in `gen/lambda.blood` where `3b3-serial-bridge` updates `use_ref` / `metafactory` and `3b4-more` adds `BridgeShape` / `erased_ret_in` / `bridge_callers` for multi-erasure `altMetafactory` bridges.
   - **Resolution:** Keep both sets of helpers cleanly in `gen/lambda.blood`, and audit `gen/serial.blood` to ensure serializable lambdas delegate multi-erasure bridge selection through the reconciled helper rather than duplicating divergent bridge rules.

4. **`Gen.lines`: `Lines` vs `Vec<u32>` (`gen/gen.blood:93,156,171`)**
   - `work/merge`, `3b3-serial-bridge`, `3e-perf-rd`, `3f5-extremes-more`: `lines: Vec<u32>`.
   - `fix/3b1-lombok-fixes`: introduces `struct Lines { at: Vec<u32>, no: Vec<u32>, ours: Vec<bool> }`, changing `Gen.lines`, initializer `Lines { at: [0u32], no: [1u32], ours: [true] }`, and `line_at`/`line_index`.
   - **Resolution:** Adopt `Lines` from `3b1-lombok-fixes` (needed to avoid emitting misleading line numbers for synthetic Lombok members) and keep `3e-perf-rd`'s cache fields (`classes_k`, `rowed`, `vtypes`, `members`, `kin`, `line_last`, `line_from`, `line_to`) and `3f5`'s `nest_depth: 0u32` in the same `Gen` struct literal.

5. **`gen.outer_slot` vs `g.slots` (`gen/gen.blood`, `gen/class.blood`, `gen/expr.blood`)**
   - `work/merge`, `3b1-lombok-fixes`, `3c1b-jdk-diff-cases`, `3e-perf-rd`, `3f5-extremes-more`: keep `outer_slot: u32` field on `Gen`.
   - `fix/3b3-serial-bridge`: removed `outer_slot` in favor of `g.slots.contains(CAP_OUTER)` (e.g., `gen/class.blood:66`).
   - **Resolution:** Standardize on `3b3-serial-bridge`'s `g.slots.contains(CAP_OUTER)` across all `gen/*.blood` files (verify `git grep outer_slot` returns zero hits post-merge).

6. **Constructor prologue (`gen/gen.blood` hunk 2–3, `3b1-lombok-fixes` × `3b3-serial-bridge`)**
   - `3b1-lombok-fixes` tracks `kept = g.m.pc() > before` across `starts_with(cx, a, bn)`.
   - `3b3-serial-bridge` replaces `starts_with` with `(how, call_at) = ctor_call_at(cx, a, bn)` for JDK 25 flexible constructor prologues.
   - **Resolution:** Use `ctor_call_at` from `3b3-serial-bridge` while preserving `kept` tracking from `3b1-lombok-fixes`.

7. **`3e-perf-rd` × `3f5-extremes-more` / `3g-emit-cleanup` (`classfile/cp.blood`, `gen/module.blood`, `gen/level.blood`, `cli/worker_loop.blood`)**
   - `classfile/cp.blood`: keep `3f5`'s JVMS bounds checks (`i - at > 255` and `dims >= 255` with `cp.note(.BadDescriptor)`) using `3e-perf-rd`'s local `text` slice.
   - `gen/module.blood`: keep `3e-perf-rd`'s interned word constants (`W_EXPORTS`, `W_OPENS`, `W_USES`, `W_PROVIDES`) **with** `3f5`'s `u64` counters (`n_needs`, `n_opens`, `n_exports`, `n_uses`).
   - `gen/level.blood` (`3c1b × 3e-perf-rd`): keep `3e-perf-rd`'s `W_VAR` + `a.c.tree.kid(n, ...)` **with** `3c1b`'s `grand.k != langserve.J_FOREACH` check.
   - `cli/worker_loop.blood` (`3e-perf-rd × 3g-emit-cleanup`): keep `3g-emit-cleanup`'s deletion of the pure-emit worker path **with** `3f5`'s `force_javac` / `REDEYE_FALLBACK_JAVAC` kill-switch (`run_persistent_worker_with_force`, `run_worker_stdio_forced`).

---

## 3. Cross-Repo Dependencies (`langserve` → `redeye`)

Merge **`uhvesta/langserve` before `uhvesta/redeye`** (or lockstep per wave) for these paired branches:

| `langserve` Branch | Paired `redeye` Branch(es) | Shared Contract |
|---|---|---|
| `fix/3b1-lombok-ls` (`a51fab24`) | `fix/3b1-lombok-fixes`, `fix/3b2-ap-gating-audit` | `lombok: bool = true` flag on `JavaSession.open_with`, `zip_holds` |
| `fix/3b3-cast-anno-ls` (`94132663`) | `fix/3b3-serial-bridge` | Cast target annotations (`CastAnnotations.java`) |
| `fix/3c-release-gate-ls` (`2367cd65`) | `fix/3c1b-jdk-diff-cases` | Java 8–25 `--release` feature & restricted-name gates |
| `fix/3c-paths-lint-ls` (`2313c241`) | `fix/3c4-lint-paths` | `JLintFile`, `JavaPlaces`, `JavaSession.open_at`, `check_module`, `java_hidden` |
| `fix/3e1-repeat-ls` (`72c1ed50`) | `fix/3e1-want-trace` | `track_wants`, `want_rounds`, `want_log`, `class_key_name` |

---

## 4. Optimal Merge Order & Risk Ratings

### 4.1 `uhvesta/langserve` (on top of `work/java-merge` `6bcdb06d`)

| Wave | Risk | Merge Method | Branches |
|---|---|---|---|
| **LS-2A** | `ZERO-CONFLICT` | Single octopus merge | `fix/3c-release-gate-ls` (`2367cd65`), `fix/3e1-pf-repeat-safe` (`983c3a2d`), `fix/3e3-ls-scaling2` (`fbabedac`) |
| **LS-2B** | `TRIVIAL` | Sequential 3-way merges | 1. `fix/3b3-cast-anno-ls` (`94132663`) — 1 hunk `java_ex.blood`<br>2. `fix/3e2-perf-ls` (`77862a85`) — clean after step 1<br>3. `fix/3e1-repeat-ls` (`72c1ed50`) — clean after steps 1–2 |
| **LS-2C** | `MANUAL` | Sequential 3-way merges | 1. `fix/3e4-pf-reader-ls` (`8b189fe0`) — 1 hunk `class_facts.blood` vs `3e2`<br>2. `fix/3e4-lazy-zip-ls` (`04a03581`) — 1 hunk `jar.blood` vs `3e4-pf-reader-ls` (+ verify `shelf.blood` `class_key_name`)<br>3. `fix/3c-paths-lint-ls` (`2313c241`) — 2 hunks `jar.blood`, 1 hunk `java_session.blood`, 1 hunk `ty.blood`<br>4. `fix/3b1-lombok-ls` (`a51fab24`) — 1 hunk `jar.blood`, 2 hunks `jdk.blood` (`lombok: bool = true`) |

*Skip in `langserve`:* `fix/3e3-ls-scaling` (`4fd4213c`, superseded by `fix/3e3-ls-scaling2`).

### 4.2 `uhvesta/redeye` (on top of `work/merge` `c483b53a`)

| Wave | Risk | Merge Method | Branches |
|---|---|---|---|
| **RD-2A** | `ZERO-CONFLICT` | Single octopus merge (11 branches, 100% file-disjoint) | `fix/3e-blood-fast-notes` (`08b02a7`), `fix/3e1-want-trace` (`8ee5d74`), `fix/3e4-pf-start-audit` (`58fc700`), `fix/3e5-ep-tier1b` (`f3b0bf9`), `fix/3f1-platform-paths` (`35f0eba`), `fix/3f2-compiler-api` (`704f476`), `fix/3f6-ci-release` (`a84c978`), `fix/3g-emit-tests-port` (`97f2907`), `fix/fuzz-verify` (`e7f91c2`), `fix/junit-ap` (`31af018`), `fix/val-edge-cases` (`bbad250`)<br>*(plus `fix/3c1-jdk-matrix-doc` for `docs/merge-plan.md`)* |
| **RD-2B** | `TRIVIAL` | Sequential 3-way merges | 1. `fix/3c1b-jdk-diff-cases` (`4505e85`) — widens `compared` to `8..=25` (0 conflicts against RD-2A)<br>2. `fix/3b4-more` (`9bff0f3`) — 0 conflicts against RD-2A/3c1b<br>3. `fix/3d-bazel-worker` (`bba8fb2`) — 0 conflicts against RD-2A/3c1b/3b4<br>4. `fix/3f4-diag-notes` (`61825b6`) — 0 conflicts against RD-2A/3c1b/3b4/3d |
| **RD-3A** | `MANUAL` | Generator + hardening cluster (sequential) | 1. `fix/3b3-serial-bridge` (`6645119`) — 1 hunk `gen/lambda.blood` vs `3b4-more`; standardize `g.slots` vs `outer_slot`<br>2. `fix/3f5-extremes-more` (`84a544d`) — 1 hunk `gen/anno.blood`, 2 hunks `gen/gen.blood` vs `3b3-serial-bridge`<br>3. `fix/3g-emit-cleanup` (`e2a196e`) — 0 conflicts vs `3f5`; cleanly removes `emit/*.blood`<br>4. `fix/3e-perf-rd` (`c6dd2bf`) — reconcile `classfile/cp.blood`, `gen/{anno,expr,gen,lambda,level,module}.blood`, `cli/{main,typed,worker_loop}.blood` per §2.4 |
| **RD-3B** | `MANUAL` | CLI / Lombok / Options / Lint convergence (sequential) | 1. `fix/3b1-lombok-fixes` (`6bbfb33`) — reconcile `Gen.lines` (`Lines`), `outer_slot` → `g.slots`, `ctor_call_at` + `kept`, scope `jdk_version < 22u16`<br>2. `fix/3b2-ap-gating-audit` (`426a130`) — clean sibling after `3b1-lombok-fixes`<br>3. `fix/3c3c-flags-tests` (`f0b01c1`) — introduce `headers` in `TypedOutcome.Classes` + flags/charsets/JNI headers<br>4. `fix/3c4-lint-paths` (`e04e9e6`) — unify `TypedOutcome.Classes(classes, headers, said)`, keep `Failed`/`Fatal`/`Rejected`, union `TypedFile` fields (16 hunks `cli/typed.blood`) |

*Skip in `redeye`:*
- Superseded ancestors: `fix/3b-lombok-processors`, `fix/3b3-generator`, `fix/3b4-parity-refusals`, `fix/3b5-diags`, `fix/3c2-switches-8-16`, `fix/3c3-options`, `fix/3e5-errorprone-audit`, `fix/3e5-ep-tier1`, `fix/3f-hardening`, `fix/3f4-diag-wording`.
- Duplicate tips: `fix/3b1-lombok-corpus-audit` (= `3b1-lombok-fixes`), `fix/3e5-ep-tier1c` (= `3e5-ep-tier1b`).
- Empty branches: `fix/val-playbook`, `fix/val3-corpus`.

---

## 5. Post-Merge Verification Checklist (After Executing Waves)

1. Confirm zero stale `outer_slot` references in `uhvesta/redeye/gen/`.
2. Confirm `TypedOutcome.Classes` has 3 elements `(classes, headers, said)` at every constructor and match arm across `cli/` (including `cli/javabuilder.blood`).
3. Confirm `compared(release)` covers `8u16..=25u16` and `jdk_version < 22u16` does not block non-Lombok/non-AP compiles.
4. Confirm `Gen.lines` uses `Lines` everywhere in `gen/gen.blood` and `gen/debug.blood`.
5. Confirm `emit/` directory is absent in `uhvesta/redeye` and `workspace.blood` / `cli/package.blood` / `worker/package.blood` no longer reference `redeye.emit`.
6. Confirm `Workspace.class_key_name` in `uhvesta/langserve/engine/idx/shelf.blood` compiles cleanly with lazy ZIP fields from `3e4-lazy-zip-ls`.
7. Run full `langserve` Java tests + `redeye` unit/parity/extremes tests after each wave boundary (LS-2A, LS-2B, LS-2C, RD-2A, RD-2B, RD-3A, RD-3B).
