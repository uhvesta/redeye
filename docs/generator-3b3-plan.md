# §3B.3 Generator & Cast-Annotation Landing Plan

Scope: `REMAINING.md` §3B.3 — serializable lambdas, intersection casts, inner-class `super(...)` / `this(...)` calls, and cast/catch type annotations across `redeye` and `langserve`.

## 1. Branch & Commit Inventory

### 1.1 `redeye`

Base reference: `work/merge` at `c483b53`. All `fix/3b3-*` branches share merge-base `3a1420a` (`Merge branch 'fix/val-round1-harness' into work/merge`); only `tools/corpus/**` changed between `3a1420a` and `c483b53`.

| Branch | Tip | Base (merge-base w/ `work/merge`) | Commits | Files touched (vs base) |
|---|---|---|---|---|
| `origin/wip/generator` (no local branch) | `582b007` | `b154208` (26 commits behind `work/merge`) | `582b007` (`wip: serializable lambdas, casts to several types, super calls of inner classes`) | 36 files (17 `gen/*.blood`, 19 `tools/parity_cases/**`; +1237 / -315) |
| `fix/3b3-generator` | `960472b` | `3a1420a` (1 commit behind `work/merge`) | `960472b` (`feat(gen): port 3B.3 serializable lambdas, intersection casts, inner super calls, and cast/catch annotations`) | 18 files (13 `gen/*.blood`, `gen/generator_3b3_tests.blood`, 4 `tools/parity_cases/**`; +1006 / -336) |
| `fix/3b3-serial-bridge` | `6645119` | `3a1420a` | `960472b`, `6645119` (`fix(gen): reconcile multi-erasure bridge selection in serial.blood and support JDK 25 flexible ctor prologues`) | 19 files (+ `gen/gen.blood`, `gen/serial.blood`, `gen/serial_bridge_tests.blood`; +1305 / -347) |
| `fix/3b3-serial-bridge-tests` | `fc6f732` | `3a1420a` | `960472b`, `6645119`, `fc6f732` (`test(gen): add pure cached unit tests for ctor prologue, serial hex/flags, and gen helpers`) | 20 files (+ `gen/serial_bridge_helpers_tests.blood`; +1470 / -347) |

Related branch outside `fix/3b3-*`:
- `fix/3b4-more` (and `fix/3b4-more-edge-tests`) contains `9bff0f3` (`fix(gen): emit altMetafactory bridges for multi-erasure lambdas and handle unnamed/multi-pattern switches (3B.3b, 3B.4)`), touching `gen/join.blood`, `gen/lambda.blood`, `gen/pattern.blood`, `gen/refusals_more_tests.blood`, and `gen/switch.blood`.

Exact files added/modified on `fix/3b3-serial-bridge-tests` (superset of `fix/3b3-generator` and `fix/3b3-serial-bridge`):
- Modified: `gen/anno.blood`, `gen/class.blood`, `gen/debug.blood`, `gen/expr.blood`, `gen/flow.blood`, `gen/gen.blood`, `gen/lambda.blood`, `gen/local.blood`, `gen/pattern.blood`, `gen/record.blood`, `gen/sig.blood`, `gen/switch.blood`
- Added: `gen/serial.blood`, `gen/generator_3b3_tests.blood` (7 tests), `gen/serial_bridge_tests.blood` (7 tests), `gen/serial_bridge_helpers_tests.blood` (7 tests)
- Added parity cases: `tools/parity_cases/java14/CastAnnotations.java`, `tools/parity_cases/java16/LocalInGeneric.java`, `tools/parity_cases/java8_lambda/LambdaInSuperArgsUsesOuter.java`, `tools/parity_cases/java8_lambda/OverloadsOfFunctionType.java`
- `package.lock` is **not** bumped on any `fix/3b3-*` branch (still pinned to `langserve` `16c67e0e`).

### 1.2 `langserve`

Base references: `work/java-merge` at `6bcdb06d`, `work/wave2` at `f0f64aa5`. `redeye` `work/merge` is pinned to `16c67e0e`.

| Branch | Tip | Base (merge-base w/ `work/java-merge`) | Commits | Files touched (vs base) |
|---|---|---|---|---|
| `origin/work/java-cast-anno` (no local branch) | `f022bfe0` | `efa4e207` | `f022bfe0` (`wip(java): annotations on casts, for the generator; not tested here`) | `engine/sem/java_ex.blood` (+9 / -4) |
| `fix/3b3-cast-anno-ls` | `94132663` | `16c67e0e` | `94132663` (`fix(java): handle annotations on cast target types in java_cast`) | `engine/sem/java_ex.blood`, `engine/spec/java_cast_anno_tests.blood` (5 tests) |
| `fix/3b3-cast-anno-ls-edge-tests` | `207c2d90` | `16c67e0e` | `94132663`, `207c2d90` (`test(java): add edge-case tests for annotations on cast target types`) | + `engine/spec/java_cast_anno_edge_tests.blood` (8 tests) |
| `fix/3b3-cast-anno-ls-fixes` | `fec9e464` | `16c67e0e` | `94132663`, `207c2d90`, `fec9e464` (`fix(java): validate cast target type annotations, skip arg groups in java_args, tighten java_cast`) | + `engine/sem/java.blood`, `engine/sem/java_check.blood`, `engine/syn/java_tree.blood`, `engine/spec/java_cast_anno_fix_tests.blood` (3 tests) |

Related branch outside `fix/3b3-*`:
- `fix/3e-ls-java-ex-fixes` (and `fix/3e-ls-java-goes-inter-fix`) contains `5ff7ba84` (`fix(java): fix java_ex H-2 through H-9 audit findings`), touching `engine/sem/java_ex.blood` and adding `engine/sem/java_ex_fixes_tests.blood`.

---

## 2. Ported vs Stranded Audit

### 2.1 `redeye`: `origin/wip/generator` (`582b007`) vs `fix/3b3-*` and `work/merge`

#### Already ported onto `fix/3b3-generator` / `fix/3b3-serial-bridge-tests`
- **Identical patches:** `gen/anno.blood`, `gen/record.blood`, and the 4 parity cases (`CastAnnotations.java`, `LocalInGeneric.java`, `LambdaInSuperArgsUsesOuter.java`, `OverloadsOfFunctionType.java`).
- **Ported with minor adaptations to `work/merge` (`3A.4` naming/safety):**
  - `gen/debug.blood` (`OUTER` renamed to `CAP_OUTER`).
  - `gen/sig.blood` (added `if i == 0` guard in `dot_before` and `deep > 0u32` guard).
  - `gen/serial.blood` (ported `Shape`, `Handle`, `shape`, `maker`, `lasting_name`, `kept_outside`, then upgraded in `6645119` with `erased_ret_in`, stricter `callers` matching, and covariant return tie-breaking + multi-erasure bridge emission).
  - `gen/lambda.blood` (`field_sig`, `lambdas_in`, `kept_as`, `uses`, `use_inst`, adapted for `work/merge`).
  - `gen/class.blood` (ported `climb` `bare`/`CAP_OUTER`, `head`/`sig_params`/`placed`, `read_back`; omitted `g.offs` / interface-assert hooks).
  - `gen/expr.blood` (ported `g.goal`, `cast_all`, cast type annotations without `checkcast`, `not_null_at`, `climb`/`outer_holder` in `new_anon`; omitted unrelated constant/null-conditional hunks).
  - `gen/flow.blood` (ported `mark_catch`; `EmptyFinally` block shortcut was already fixed independently on `work/merge` in `a0191c3`).
  - `gen/gen.blood` (ported `lam_ctor`, `ref_sig`, `serials`, `lam_sig`, `lam_var`, `goal`, dropped `outer_slot`, updated `fields`/`method`; `6645119` also added `ctor_call_at` for flexible ctor prologues; omitted `null_as`, `offs`, `find_trails`, `super_init`/`silent_ctor` `kept`, compact-ctor component check).
  - `gen/local.blood` (ported `L_LOST`, `is_within`, `CAP_OUTER`, `outer_field`, `anon_ctor` signature updates; omitted unrelated hunks).
  - `gen/pattern.blood` (ported `mark_local` in `bind`; omitted `leaves`/`with_label`/`drop_idle_line` refactor).
  - `gen/switch.blood` (ported `word_index` split; omitted `offs`/`find_off`/`map_class` interface-assert emission).

#### Still stranded on `origin/wip/generator` (intentionally excluded from §3B.3)
None of the following are in `fix/3b3-*` or `work/merge` (except `EmptyFinally.java`, already fixed on `work/merge` in `a0191c3`):
- **4 whole `gen/*.blood` files:**
  - `gen/assert.blood` — shared `$assertionsDisabled` synthetic holder for `assert` inside interfaces (`OffHome`, `find_off`, `off_shared`, `off_probe`, `assert_init` taking `top: langserve.Ref`). Paired with omitted `g.offs` hunks in `gen/gen.blood`, `gen/class.blood`, `gen/switch.blood`.
  - `gen/box.blood` — `taken` helper for string concatenation when a branch is a constant conditional evaluating to `null`.
  - `gen/homes.blood` — `far` helper for out-of-reach constant fields, `super_of` handling in `home`, and `&&`/`||` short-circuit pruning in `early`.
  - `gen/stmt.blood` — 1-line guard `if yes != 0u32 { let _ = g.m.pc() }` in `loop_`.
- **Omitted hunks in shared `gen/*.blood` files:**
  - `gen/expr.blood`: `J_SWITCH` arm check, `&&`/`||` `constant_home`, `null_as` for null-only conditionals, `passed_over` for unevaluated enclosing receivers (JDK 18+), `known_field` calling `far`/`passed_over`, `super_init` / `new_` `kept` adjustments.
  - `gen/gen.blood`: `null_as`, `offs`, `find_trails` rewrite, compact-ctor inner-class component refusal, `super_init`/`clinit` interface-assert wiring.
  - `gen/pattern.blood`: `ends`/`stay`/`leaves`/`with_label` labeled-break tracking and `drop_idle_line` in `hoisted_stmt`.
  - `gen/switch.blood`: `g.offs` checks in `has_map`/`find_maps`/`map_class`.
- **11 stranded parity cases** (10 not in `work/merge`; `EmptyFinally.java` already on `work/merge` via `a0191c3`):
  - `tools/parity_cases/java16/PatternsAndLabels.java`, `PatternsAndLabels2.java`
  - `tools/parity_cases/java8_codegen/AssertInInterface.java`, `DecidedConditions.java`, `EmptyFinally.java` (already in `work/merge`), `NullConditionals.java`
  - `tools/parity_cases/java8_lambda/AnonInSuperArgsUsesOuter.java`, `AnonInSuperOfInner/{A,B}.java`, `LambdaInInnerCtor/{A,B}.java`
  - `tools/parity_cases/java8_types/AnnotatedConstructor/{p/Holder,q/Part}.java`, `ConstantsOutOfReach/{p/S,q/K7}.java`

### 2.2 `langserve`: `origin/work/java-cast-anno` (`f022bfe0`) vs `fix/3b3-*` and `work/wave2`

- `origin/work/java-cast-anno` (`f022bfe0`) is **already copied verbatim** into `work/java-merge` via `348aa0ce` (ancestor of `work/wave2`). Neither `f022bfe0` nor `94132663` / `207c2d90` / `fec9e464` are ancestors of `work/wave2`.
- **Still missing from `work/java-merge` and `work/wave2`:**
  - `94132663`: `T_IDENT` validation on `@Ann` and `first` inside `java_cast` + `engine/spec/java_cast_anno_tests.blood`.
  - `207c2d90`: `engine/spec/java_cast_anno_edge_tests.blood`.
  - `fec9e464`: `java_cast` rewrite using `jt_type` + `AMP` loop + `AT ... PATHSEP` check (`engine/sem/java_ex.blood`); `is_open` arg-group skip in `Q.java_args` (`engine/sem/java.blood`); `J_CAST` target-type annotation checking via `q.jc_type_anns` (`engine/sem/java_check.blood`); `engine/spec/java_cast_anno_fix_tests.blood`.
- **Already superseded in `work/wave2`:**
  - `fec9e464`'s 1-line `engine/syn/java_tree.blood` hunk (`toks[k + 1].kind == T_IDENT` in `jt_plain`) was already landed in `work/wave2` by `9255f5f9` (`fix/3e-ls-syn-fixes-b`) inside `jt_plain_d`.

---

## 3. Conflicts & Overlaps with `work/wave2` and Sibling Branches

### 3.1 `langserve`: `fix/3b3-cast-anno-ls-fixes` vs `work/wave2` (`f0f64aa5`)

Verified via read-only `git merge-tree` against `work/wave2`:

| File | Wave 2 commits touching file (since `16c67e0e`) | Merge status | Resolution |
|---|---|---|---|
| `engine/sem/java_ex.blood` | 13 (incl. `348aa0ce` copying `f022bfe0`) | **CONFLICT** at `java_cast` (lines 38–56) | Keep `fec9e464`'s `jt_type` + `AMP` + `AT ... PATHSEP` `java_cast` implementation (supersedes `348aa0ce`'s unvalidated `AT` skip loop). Re-check H-2..H-9 audit changes if `fix/3e-ls-java-ex-fixes` (`5ff7ba84`) merges in Wave 2/3 (`5ff7ba84` does not touch `java_cast`). |
| `engine/sem/java_check.blood` | 9 | **CONFLICT** at `J_CAST =>` (moved from line 1365 to 1449) | Insert `fec9e464`'s `was_doubt` / `jc_type_anns` loop right after `let k = c.tree.kid(n, n.n.to_u64() - 1)` and before `q.jc_x(cx, mut c, k)`. `Q.jc_type_anns` still exists in `work/wave2` (lines 1308, 1849). |
| `engine/syn/java_tree.blood` | 4 (incl. `9255f5f9`) | **CONFLICT** at `jt_plain_d` (refactored w/ `JK_YIELD` + `safe`) | Drop `fec9e464`'s hunk; keep `work/wave2`'s `jt_plain_d` line 273 verbatim (it already has `&& toks[k + 1].kind == T_IDENT`). |
| `engine/sem/java.blood` | 18 | Clean auto-merge (shifted line 4949 -> 5187) | Keep `fec9e464`'s `else if is_open(cx.toks[j]) { past_group(cx.toks, j) }` inside `Q.java_args`. |
| `engine/spec/java_cast_anno*.blood` (3 files) | 0 | Clean add | Take all 3 test files (16 tests total). |

### 3.2 `redeye`: `fix/3b3-serial-bridge-tests` vs `work/merge` and `fix/3b4-more`

- **vs `work/merge` (`c483b53`):** `git merge-tree` reports **zero conflicts** (only `tools/corpus/**` moved since `3a1420a`).
- **vs `fix/3b4-more` (`9bff0f3`):** **semantic & symbol collision:**
  - Both `fix/3b3-serial-bridge` (`gen/serial.blood`) and `fix/3b4-more` (`gen/lambda.blood`) define a top-level `fn erased_ret_in(...)` in namespace `redeye.gen` (duplicate symbol error if both merge as-is).
  - Both branches modify `gen/lambda.blood` and implement multi-erasure bridge selection independently (`callers` in `gen/serial.blood` vs `bridge_callers` / `BridgeShape` in `gen/lambda.blood`).
  - Also note `fix/3b4-more` touches `gen/pattern.blood` and `gen/switch.blood`, which `fix/3b3-generator` modifies lightly.

---

## 4. Minimal Ordered Steps to Land §3B.3 (After Wave 2/3 Merge)

1. **Land `langserve` §3B.3 cast-annotation fixes on top of merged Wave 2/3 (`work/java-merge`):**
   - Cherry-pick/rebase `fix/3b3-cast-anno-ls-fixes` (`94132663`, `207c2d90`, `fec9e464`) squashed or as a clean 1–2 commit series:
     - `engine/sem/java_ex.blood`: apply `fec9e464`'s `java_cast` directly over `348aa0ce`'s version (ignore `94132663`'s intermediate loop).
     - `engine/sem/java_check.blood`: insert the `was_doubt` / `jc_type_anns` block at `J_CAST =>` before `q.jc_x`.
     - `engine/sem/java.blood`: keep the `is_open` branch in `Q.java_args`.
     - `engine/syn/java_tree.blood`: drop the hunk (already covered by `9255f5f9`).
     - Keep all 3 test files (`java_cast_anno_tests.blood`, `java_cast_anno_edge_tests.blood`, `java_cast_anno_fix_tests.blood`).
   - Run `langserve` Java tests (must pass all existing + 16 new cast-annotation tests).
   - Advance `langserve` branch and record the resulting commit hash.
2. **Merge `redeye` `fix/3b3-serial-bridge-tests` (contains `960472b`, `6645119`, `fc6f732`):**
   - It merges cleanly onto `work/merge` `c483b53`; rebase onto post-Wave-2/3 `work/merge` if any Wave 2/3 `gen/*` branch moved `gen/anno.blood`, `gen/class.blood`, `gen/expr.blood`, `gen/flow.blood`, `gen/gen.blood`, `gen/lambda.blood`, `gen/local.blood`, `gen/pattern.blood`, `gen/sig.blood`, or `gen/switch.blood`.
   - Bump `package.lock` to the Step 1 `langserve` commit hash so cast annotations work end-to-end.
   - Run unit tests (incl. 21 new tests across `generator_3b3_tests.blood`, `serial_bridge_tests.blood`, `serial_bridge_helpers_tests.blood`), `parity.py` (check `CastAnnotations`, `LocalInGeneric`, `LambdaInSuperArgsUsesOuter`, `OverloadsOfFunctionType`), and the corpus check (0 class diffs; verify refusal count drops).
3. **Reconcile `fix/3b4-more` (`9bff0f3`) if merging §3B.4 afterwards:**
   - Do **not** merge `9bff0f3`'s `gen/lambda.blood` bridge code on top of `fix/3b3-serial-bridge` as-is: reuse `erased_ret_in` and `callers` from `gen/serial.blood` (drop the duplicate `erased_ret_in` / `bridge_callers` / `BridgeShape` from `9bff0f3`), keeping only `9bff0f3`'s switch/pattern/join changes and non-duplicate tests.
4. **Leave non-§3B.3 `origin/wip/generator` leftovers for separate, scoped PRs (do not bundle into §3B.3):**
   - Interface `assert` holder (`gen/assert.blood` + `g.offs` in `gen/gen.blood`, `gen/class.blood`, `gen/switch.blood` + `AssertInInterface.java`).
   - Constant-conditional concat / null-conditional / out-of-reach constant home fixes (`gen/box.blood`, `gen/homes.blood`, `gen/expr.blood` leftovers, `DecidedConditions.java`, `NullConditionals.java`, `ConstantsOutOfReach`).
   - Labeled-break pattern scope tracking (`gen/pattern.blood` leftovers, `PatternsAndLabels{,2}.java`).
   - `gen/stmt.blood` 1-line `if yes != 0u32` guard and remaining parity cases (`AnonInSuperArgsUsesOuter`, `AnonInSuperOfInner`, `LambdaInInnerCtor`, `AnnotatedConstructor`).
   - Drop `EmptyFinally.java` from the backlog (already covered on `work/merge` by `a0191c3`).
   - Keep `origin/wip/generator` and `origin/work/java-cast-anno` untouched as historical references until Step 4 items are triaged.
