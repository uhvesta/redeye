# JEP 512 Compact Source Files — `redeye` Exact Line Map on `557d4f1`

Status: pure prep against `redeye` `stage/redeye-w3-ultra-6` (`557d4f1`), pinned to `langserve` `6bcdb06d` (see `package.lock`).

## 1. Why Full Emission Is Not Wired Yet

At `package.lock` commit `6bcdb06daf1e3a1103b52c20d5759c4d2e71dfe8`:

- `Q.jd_is_implicit_file(q: Q, file: u32) -> bool` **exists** (`engine/sem/java_decl.blood:2523`).
- `Q.jattr_implicit_name` does **NOT** exist yet.
- `langserve` attribution/binary naming (`Q.ja_home`, `Q.jattr_name`, `Q.ja_call`, `Q.ja_class_desc_into`, `Q.jattr_binary`, `ja_tail`, `Q.ja_name*`) does **NOT** yet handle compact source files (`9b9404aa:docs/3c-jep512-remaining-steps.md` §3).

What landed in this prep commit (`fix/3c-jep512-redeye-prep`):

- `gen/jep512.blood`: pure local constants & helpers (`IMPLICIT_CLS = 0xFFFFFFFEu32`, `JEP512_MIN_LEVEL = 69u16`, `IMPLICIT_CLS_ACCESS = 0x0030u16`, `is_implicit_cls_ref`, `is_compact_level_ok`, `is_compact_root_kid_ok`, `is_compact_tree`, `compact_source_stem`, `is_ascii_java_ident_start`, `is_ascii_java_ident_part`, `is_restricted_type_name`, `is_valid_implicit_stem`, `compact_class_bytes_name`).
- `gen/level.blood:14-20`: strict `level >= 69u16` gate in `Gen.no_newer` using `is_compact_level_ok` and `is_compact_tree` (refuses compact source files below Java 25 with `"compact source file"`; at `level >= 69u16`, `Gen.classes:616` continues refusing with `"top-level declaration"` until Wave 4 lands).
- `gen/jep512_stem_tests.blood`: pure cached unit tests for stem validation, level gating, root-child filtering, sentinel checks, and `Gen.file` level-68/override refusal vs level-69 fallthrough.

## 2. Refreshed Line Map (`e7d1a88` / `9b9404aa` §5 -> `557d4f1`)

Line numbers in `557d4f1` shifted substantially from both `e7d1a88` and `9b9404aa` §5. Every row below was read directly from `557d4f1`:

| Area | `9b9404aa` §5 (`e7d1a88`) | Actual lines on `557d4f1` | Exact Wave 4 wiring change |
|---|---|---|---|
| `Gen` state fields | (not listed) | `gen/gen.blood:37-195`, `Gen.new`: `197-206` | Add `compact_file: bool` and `implicit_name: str` (init `false`, `""`). |
| `Gen.file` setup | (not listed) | `gen/gen.blood:504-507` | Set `g.compact_file = q.jd_is_implicit_file(cx.file)` and `g.implicit_name = q.jattr_implicit_name(cx.file)` (fallback: `compact_class_bytes_name(source)`) before `g.survey`. |
| `Gen.file` idle-outer loop | (not listed) | `gen/gen.blood:529-532` | Calls `g.inner(q, r)` -> `is_inner(q, r)` -> `holder(q, r)`; safe once `is_inner` guards `is_implicit_cls_ref`. |
| `Gen.no_newer` level gate | `gen/level.blood:12-60` | `gen/level.blood:12-72` (`13-20` **already landed**) | Keep existing `is_compact_level_ok(level)` gate; optionally also check `g.compact_file` once `q.jd_is_implicit_file` is aligned with `file.pkg.len == 0`. |
| `Gen.survey` synthetic host | `gen/local.blood:10-55` (`40-54`) | `gen/local.blood:11-75` (`47-74`) | Reuse `IMPLICIT_CLS` from `gen/jep512.blood`. When `g.compact_file`: `g.decl.insert(IMPLICIT_CLS, a.c.tree.root)`, `g.all.push(a.c.tree.root)`. For top-level `J_CLASS` (`u.k == J_UNIT`), record `of = IMPLICIT_CLS` in `g.all_of` / `g.of_at` / `g.mate` (lines `65-68`); keep `g.spot` unset (line `70`). |
| `Gen.spot_at` | (not listed) | `gen/local.blood:78-101` (`88`, `93-94`) | Line `88` handles `J_UNIT` (returns `L_INNER`). Line `94` calls `g.inner(q, h_cls)` — safe once `is_inner` guards `is_implicit_cls_ref`. |
| `holder` | `gen/sig.blood:16-25` | `gen/sig.blood:16-25` | Add `Gen.holder_of(q, r)` (or pass `compact_file` flag): if `is_implicit_cls_ref(r)` return `NOWHERE`; if `g.compact_file && r.file == g.file_id && p == langserve.NONE` return `Ref { file: r.file, sym: IMPLICIT_CLS }`. Keep `holder` returning `NOWHERE` for `IMPLICIT_CLS` so `host` loop at `gen/class.blood:352` terminates. |
| `Gen.classes` top-level refusal | `gen/gen.blood:392-413` (`398`) | `gen/gen.blood:607-631` (`614-617`) | Replace line `616` with: `if (if g.compact_file { !is_compact_root_kid_ok(n.k) } else { n.k != langserve.J_CLASS && n.k != langserve.J_EMPTY }) { g.no(cx, n, "top-level declaration") }`. |
| `Gen.class` synthetic class | `gen/class.blood:98-291` | `gen/class.blood:111-325` | Branch on `id == a.c.tree.root` (or add small `Gen.implicit_class` sharing loops): `r = Ref { file: cx.file, sym: IMPLICIT_CLS }`, `me = g.implicit_name`, `sup = "java/lang/Object"`, `ifs = []`, `generic = false`, `access = IMPLICIT_CLS_ACCESS` (`0x0030u16`, verify vs `javac 25` `javap -v`), `SourceFile = source`, `ks = kids(a, n)`. Skip `q.w.x.sym(r)` reads (lines `116, 125, 139, 165, 173, 316`). |
| Default `<init>()V` | `gen/class.blood:227`, `gen/gen.blood:690` | `gen/class.blood:257`, `gen/gen.blood:996` | `gen/class.blood:257`: emit `<init>()V` with flags `0u16` (verify package-private vs `javac 25` `javap -v`). `gen/gen.blood:996`: skip `g.line(cx, cls.t - 1u32)` (both occurrences) when `cls.k == langserve.J_UNIT`. Also check `gen/gen.blood:894` (`q.w.x.sym(g.c.r).flags & S_RECORD`) and `1033` (`is_rec_ctor`) — guard `!is_implicit_cls_ref(g.c.r)`. |
| `EnclosingMethod` | `gen/class.blood:267-281` | `gen/class.blood:298-314` (`312`) | Line `312`: use `g.bin_of(q, nest)` instead of `q.jattr_binary(nest)`. |
| `Gen.nesting` & `NestHost`/`NestMembers` | `gen/class.blood:316-362` | `gen/class.blood:350-415` (`352, 376, 378, 387, 391, 393`) | Route `holder` through `g.holder_of(q, ...)` and `q.jattr_binary` through `g.bin_of(q, ...)`. Guard line `387` with `!is_implicit_cls_ref(r)`. |
| `Gen.inner_rows` | `gen/class.blood:364-385` (`369`) | `gen/class.blood:417-441` (`422, 427`) | Line `422`: use `g.bin_of(q, g.holder_of(q, m))`. Line `427`: guard `!is_implicit_cls_ref(h)` before `q.w.x.sym(h).kind`. |
| `Gen.add_row` | (not listed) | `gen/class.blood:444-450` (`445`) | Use `g.holder_of(q, r)` so top-level nested `R` gets an `InnerClasses` entry under `IMPLICIT_CLS`. |
| `Gen.cname` & `Gen.note_type` | `gen/gen.blood:254-257` | `gen/gen.blood:355-385` (`374, 377`), `403-406` (`404`) | Handle `x.sym == NONE && g.compact_file && x.file == g.file_id` in `Gen.cname` (line `374`) and route `holder` / `q.jattr_binary` through `g.holder_of` / `g.bin_of` in `Gen.cname` (`377`) and `Gen.note_type` (`404`). |
| `Gen.fields` & `Gen.member` | `gen/gen.blood:432, 523-531` | `gen/gen.blood:641-676` (`650`), `781-794` | Line `650`: `let at = g.holder_of(q, r)` (and guard `Gen.placed` below). `Gen.member` takes `owner = g.cls`, so top-level field/method owners work once `g.cls` is `IMPLICIT_CLS`. |
| `Gen.finish` | (not listed) | `gen/class.blood:952-970` (`954`) | Guard line `954`: skip `bases_of(mut q, r)` when `is_implicit_cls_ref(r)` (implicit class always extends `java/lang/Object`). |
| `Gen.trail_line` | (not listed) | `gen/gen.blood:578-590` (`584`) | `top_of(q, g.c.r)` returns `IMPLICIT_CLS` when routed through `g.holder_of`; `g.decl.lookup(IMPLICIT_CLS)` finds `a.c.tree.root`. |

## 3. Extra `IMPLICIT_CLS` / `q.w.x.sym(...)` Hazards Found on `557d4f1`

These sites were not called out in `e7d1a88` / `9b9404aa` §5, and will panic or misclassify if `IMPLICIT_CLS` flows into them unguarded:

1. `gen/sig.blood:32` (`is_inner`): calls `q.w.x.sym(h)` on `h = holder(q, r)` — guard `h.sym != IMPLICIT_CLS` (return `false` until `javac 25` check confirms top-level non-static `class Inner {}` inside a compact source file).
2. `gen/sig.blood:53` (`Gen.placed`): `while s.sym != langserve.NONE` calls `g.whole(mut q, s)` -> `q.java_self(s)` — stop when `is_implicit_cls_ref(s)`.
3. `gen/sig.blood:108` (`qualified`): calls `q.w.x.sym(holder(q, r)).h` — guard `is_implicit_cls_ref`.
4. `gen/sig.blood:143` (`is_local`): `holder(q, r).sym != q.w.x.sym(r).parent` would falsely mark top-level `record R` as local when `holder` returns `IMPLICIT_CLS` and `sym.parent == NONE`. Compare against `NONE` when `g.compact_file && is_implicit_cls_ref(h)` (or track top-level member classes explicitly).
5. `gen/class.blood:25-26` (`inner_flags`): calls `q.w.x.sym(h).kind` — guard `!is_implicit_cls_ref(h)`.
6. `gen/class.blood:165` (`Gen.class`): calls `q.w.x.sym(nest).kind` — guard `!is_implicit_cls_ref(nest)`.
7. `gen/reach.blood:159` (`Gen.in_one`): calls `q.w.x.sym(Ref { file: g.file_id, sym: h.host }).kind` — guard `h.host != IMPLICIT_CLS`.
8. `gen/switch.blood:22-33` (`Gen.binary`): route `!is_map(r)` through `g.bin_of(q, r)` and line `24` through `g.holder_of(q, r)`.
9. `gen/switch.blood:35-38` (`top_of`): route `holder(q, at)` through `holder_of` (or terminate at `IMPLICIT_CLS`).
10. `gen/lambda.blood:47` (`Gen.field_sig`): calls `g.placed(mut q, cx, at, g.c.r, raw)` — covered once `Gen.placed` stops at `IMPLICIT_CLS`.
11. `gen/lambda.blood:16-42` (`Gen.find_lambdas`), `gen/homes.blood:79-97` (`Gen.homes`), `gen/reach.blood:401-441` (`Gen.hop_methods`), `gen/serial.blood:232-240` (`Gen.read_back`): all iterate `ks` or `g.hops` / `g.serials` and do **not** read `q.w.x.sym(g.c.r)` directly — safe as long as `g.c.kind == langserve.K_CLASS` (not `K_INTERFACE` / `K_ENUM`) and `g.c.outer == 0u32`.
12. `gen/gen.blood:1094` (`Gen.clinit`): calls `g.line(cx, cls.a)` and `g.assert_init(mut q, top_of(q, g.c.r))` — verify `cls.a` is safe for `J_UNIT` (use first static member token if `cls.k == langserve.J_UNIT`) and check `assert_init` for `IMPLICIT_CLS`.
13. `gen/class.blood:123`: `let me = g.bin_of(q, r)` (for `IMPLICIT_CLS`, returns `g.implicit_name`).

## 4. Minimal `Gen` Helper Pair for the Wave 4 Wiring Commit

```blood
/// Binary name of `r`, returning `g.implicit_name` for the compact-source synthetic host.
fn Gen.bin_of(g: Gen, q: langserve.Q, r: langserve.Ref) -> str {
    if g.compact_file && r.file == g.file_id && (is_implicit_cls_ref(r) || r.sym == langserve.NONE) {
        return g.implicit_name.clone()
    }
    q.jattr_binary(r)
}

/// Enclosing class of `r`, mapping top-level compact-source members to `IMPLICIT_CLS`
/// and returning `NOWHERE` for `IMPLICIT_CLS` itself so `host` loops terminate.
fn Gen.holder_of(g: Gen, q: langserve.Q, r: langserve.Ref) -> langserve.Ref {
    if is_implicit_cls_ref(r) { return NOWHERE }
    let h = holder(q, r)
    if h.sym == langserve.NONE && g.compact_file && !is_map(r) && r.file == g.file_id {
        return langserve.Ref { file: r.file, sym: IMPLICIT_CLS }
    }
    h
}
```
(Note: double-check `q.jattr_binary` signature/effects in Wave 4 — if it needs `needs { langserve.Stop }`, add that to `Gen.bin_of`.)

## 5. Verification Checklist (Once Wave 4 Lands)

1. Compare `javap -v` against `javac 25` for `tools/parity_cases/java25/CompactSource.java`:
   - Class flags (`0x0030` vs visibility flags).
   - Default `<init>()V` flags, `LineNumberTable`, and field initializer order (`this.n = 3;`).
   - `NestHost` / `NestMembers` / `InnerClasses` for `CompactSource$R`.
   - `EnclosingMethod` for local/anonymous classes inside top-level `main()`.
2. Confirm top-level non-static `class Inner {}` inside a compact source file (JLS 8.1.8: inner class of the implicit class) and `static class Nested {}`.
3. Add `neg_release` cases (`CompactSource25`, `CompactJavaBase25`, `JavaLangIO25`, `ModuleImport25`) and JEP 512 launch-precedence parity cases per `9b9404aa` §6.
4. Check non-ASCII identifier stems if needed (current `is_valid_implicit_stem` is ASCII-only).
