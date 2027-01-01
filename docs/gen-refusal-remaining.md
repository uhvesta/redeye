# Remaining Top-15 `gen/` Refusals — Blockers and Dependencies

Status against `work/merge` (`c483b53`) and `docs/gen-refusal-audit.md` (on `fix/3e-gen-refusal-audit`), after excluding the branches already covering Top-15 items and safety/bug fixes:

- `fix/3e-gen-expr-refusals` (`d079f98`, Rank #15)
- `fix/3e-gen-pattern-refusals` (`5a52e88`, Rank #14)
- `fix/3e-gen-pattern-b6-fix` (`0fd53bb`)
- `fix/3e-gen-throws-bugs-fix` (`58e327a`)
- `fix/3e-gen-jt-unk-fixes` (`8b21036`)
- `fix/3e-gen-box-bugs-fix` (`fa086b1`)
- `fix/3e-gen-reach-lambda-bugs-fix` (`980bb5f`)
- `fix/3e-gen-class-rec-mod-fixes` (`d1e54f4`)
- `fix/3e-gen-debug-local-fixes` (`4bf7afd`)
- `fix/3e-gen-audit-tail-fixes` (`5b89ec8`)

Every remaining Top-15 refusal site on `work/merge` either:
1. is already implemented on an unmerged Wave 2/3 or sibling `fix/3e-gen-*` branch,
2. depends on unmerged `langserve` support,
3. overlaps one of the branches listed above, or
4. intentionally guards a JLS-invalid construct or an unverified bytecode-parity edge case (kept refused per redeye's conservative fallback rule).

No production `gen/*.blood` code was changed on this branch. Pure boundary unit tests are added in `gen/refusal_safe_unlocks_tests.blood` (uncompiled/unrun in this pure-authoring environment).

## Rank-by-Rank Status

| Rank | Refusal Site(s) on `c483b53` | Exact Blocker / Dependency |
|---:|---|---|
| 1 | `gen/lambda.blood:272` (`"serializable lambda"`) | Fixed on unmerged Wave 2/3 branch `fix/3b3-serial-bridge` (`960472b` / `6645119`) via new `gen/serial.blood`. Also near `980bb5f` (`gen/lambda.blood:278` in `Gen.odd_target`). |
| 2 | `gen/lambda.blood:280` (`"lambda with several erasures"`) | Fixed on unmerged Wave 2/3 branches `960472b` / `6645119` and `9bff0f3` (`altMetafactory` bridges). Overlaps `980bb5f` (`gen/lambda.blood:278` in `Gen.odd_target`). |
| 3 | `gen/expr.blood:300` (`"cast to several types"`) | Fixed on unmerged Wave 2/3 branch `fix/3b3-serial-bridge` (`960472b`, intersection casts). |
| 4 | `gen/anno.blood:266`, `gen/expr.blood:311` (`"type annotation in code"`) | Partially relaxed on unmerged `960472b` (cast/catch/pattern type annotations; sets `g.why_at`). `gen/anno.blood:266` is also edited on `fix/3e-gen-anno-fastpaths` (`cb55c4e`), paired with unmerged `langserve` `aa280f9a`. |
| 5 | `gen/anno.blood:416,420,421,487` (`"type annotations on a variable"`) | `416` (`> 1`): reinforced by `fix/3e-gen-anno-bugs-fix` (`0667ad0` adds a second `> 1` guard after `g.walk`); `put_code_marks` repeats `localvar_target` ranges per entry and ordering is unverified. `416`/`487` (`var`): `langserve` `jattr_annos` (`engine/sem/java_anno.blood:60`) does not suppress `type_use` for dual `@Target({LOCAL_VARIABLE, TYPE_USE})` on `var` (JLS 9.7.4), and `Gen.on_modified` (`gen/anno.blood:731`) compares `"var"` against resolved `TY_INST` class names. `420` (`IN_SHARED`): `g.tas` lacks per-constructor scoping. `421` (`Opts.vars && !g.once`): `g.tas` / `g.m.ranges` keys local ranges by UTF-8 name constant-pool index instead of slot/node identity. |
| 6 | `gen/anno.blood:643–876` (`g.unplaced`) | 3 sites (`686`, `690`, `733`) relaxed on unmerged `960472b`; empty diamond `<>` at `690` fixed on `fix/3e-gen-anno-bugs-fix` (`0667ad0`). Remaining sites are either JLS-illegal annotation positions (`696` package name, `759` C-style array dims after name, `866` `permits`), multi-declarator dimension parity guards (`746`), or defensive token/AST alignment checks (`643, 660, 668, 670, 685, 702, 730, 731, 735, 748, 771, 783, 787, 808, 811, 820, 825, 837, 857, 876`). |
| 7 | `gen/anno.blood:223,226,233,238` (`bridge_marks`) | `223`: depends on `langserve` exposing method annotations from external class files (only `JF_ANNOTATED` flag exists, and `q.w.class_facts` is only populated for JARs — external source stubs default `bare = false` and also refuse at `223`). `226`: depends on `q.text(r.file)` returning source text for other files. `233`/`238`: defensive not-found guards. |
| 8 | `gen/gen.blood:587`, `gen/local.blood:287` (`"outer instance of the superclass"` / `"instance around a superclass"`) | Partially fixed on unmerged `960472b` (`L_LOST`, `CAP_OUTER`, `g.outer_holder` at `gen/local.blood:287`). `4bf7afd` also touches `gen/local.blood:345` in `Gen.anon_ctor`. Remaining full support overlaps `960472b`. |
| 9 | `gen/pattern.blood:154,229,291,531` (unnamed `_` & multi-label pattern cases) | Fixed on unmerged Wave 2/3 branches `79c2478` / `9bff0f3`. `0fd53bb` also touches `gen/pattern.blood:229`. |
| 10 | 10x `"throws clause"` (`gen/gen.blood:626,627`, `gen/lambda.blood:511,515`, `gen/class.blood:772,774`, `gen/anno.blood:813`, `gen/local.blood:349`, `gen/reach.blood:430,432`) | The 3 `redeye`-owned bugs (`gen/lambda.blood:515`, `gen/local.blood:349`, `gen/anno.blood:813`/`816`) are fixed on `fix/3e-gen-throws-bugs-fix` (`58e327a`). The remaining 7 trigger sites are blocked on unmerged `langserve` fixes L1–L6 (see `fix/3e-gen-throws-audit:docs/gen-throws-audit.md`: 4000-byte `sym.params` cap, `,`-splitting inside balanced groups, `missed` tainting, unbounded `?` erasure, `$` handling). |
| 11 | `JT_UNK` refusals (`gen/expr.blood:717,719,732,769,786,811,827`, `gen/class.blood:135,138,142`) | Ordering side-finding at `gen/expr.blood:810–811` fixed on `fix/3e-gen-jt-unk-fixes` (`8b21036`). Remaining sites are blocked on unmerged `langserve` fixes P1–P4 (see `fix/3e-gen-jt-unk-audit:docs/gen-jt-unk-audit.md`: `ja_actual`, `ja_elem`, `jattr_ty`/`ja_plain_call`, `java_written`) or near-unreachable `q.over(14)` / malformed-`Ty` safety guards. |
| 12 | `gen/anno.blood:797` (`"receiver parameter"`) | Fixed on unmerged Wave 2/3 branch `960472b` (`params_of` / `TA_RECEIVER`). |
| 13 | `gen/anno.blood:145` (`"repeated annotation"`) | Fixed for `SOURCE` annotations inside `CLASS`/`RUNTIME` containers on `fix/3e-gen-anno-repeat-fix` (`38bca58`), paired with unmerged `langserve` A3 (`aa280f9a`). Non-repeatable annotations (`x.box_.file == NONE`) remain invalid per JLS 9.6.3 / 9.7.5. |
| 14 | `gen/pattern.blood:414,407,442,350,352,359`, `gen/join.blood:127,154,174` | Fixed on `fix/3e-gen-pattern-refusals` (`5a52e88`), `fix/3e-gen-pattern-b6-fix` (`0fd53bb`), and `fix/3e-gen-audit-tail-fixes` (`5b89ec8`). `gen/pattern.blood:359` (incomparable ref types losing upper-bound info) intentionally kept conservative. |
| 15 | `gen/expr.blood:1082,1099,1227`, `gen/reach.blood:331,340` | `gen/expr.blood:1082` and `1227` fixed on `fix/3e-gen-expr-refusals` (`d079f98`). `gen/expr.blood:1099` and `gen/reach.blood:331,340` (`"compound assignment to an object"`) guard non-`+=`/step ops on non-wrapper reference types (and non-numeric RHS on primitives) per JLS 15.14.2 / 15.15.1 / 15.26.2; `+=` on `String` and `Object` already compiles. (Note: boxed numeric `++`/`+=` through a synthetic `access$NNN` hop in `gen/reach.blood:326` is a separate hop-lowering issue, not a safe refusal removal.) |

## Merge-Disjointness Check

No existing `gen/*.blood` files were modified on `fix/3e-gen-refusal-safe-unlocks`, so this branch is strictly hunk-disjoint from all 10 listed branches as well as the Wave 2/3 and sibling `fix/3e-gen-*` branches.
