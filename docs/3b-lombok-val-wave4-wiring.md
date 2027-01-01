# Wave 4 Wiring Check: `lombok.val` (`redeye` ↔ `langserve`)

Cross-repo API and integration check between:
- `redeye` `fix/3b-lombok-val-tests` (`a09bb01`, plus `cli/lombok.blood` and `cli/typed.blood` on `557d4f1`)
- `langserve` `stage/ls-wave4-complete` (`4b925efd`, specifically `40c1887c` and `e8439fa1`)

`cli/lombok.blood` is intentionally untouched in this commit.

## 1. Public APIs Exposed by `langserve` `4b925efd`

`4b925efd` contains the low-level `namespace langserve` helpers only. It does **not** yet contain `docs/3b-lombok-val-delegate-api.md` (present at `78e4c21b`), `ValSite`, `ValTypeResult`, `JavaSession.java_val_types`, `Q.java_val_types`, or any `@Delegate` query API beyond `Q.java_has_lombok_delegate` (`engine/sem/java.blood:1551`). Neither new file is re-exported through `java_frontend/` or called outside its own `*_tests.blood` file.

### `engine/sem/java_source_ty.blood` (`40c1887c`)
- `pub fn Q.java_source_ty(mut q: Q, t: Ty, at_file: u32, in_scope: [Ref], allow_wild: bool, depth: u32, allow_null_obj: bool = false) -> Result<str, str>` (line 59)
  - Emits strict, import-independent FQN Java source types with `.`-separated nested type chains (for example `pkg.Outer<A>.Inner<B>`, `pkg.Outer.StaticNested<B>`).
  - Preserves full generic type arguments (no erasure).
  - Refuses: `depth > 16`, `TY_UNKNOWN`/`!t.known()`, `W_MIXED`, `W_LOWER`, wildcards when `!allow_wild`, primitive wildcard bounds, `null` except top-level (`depth == 0`) when `allow_null_obj == true` (renders `"java.lang.Object"`), `"&"` intersection, `"void"` array elements, non-denotable builtins, synthetic/out-of-scope/shadowed `TY_VAR` (`r.file == NONE`, `r.sym == NONE`, unnamed, or shadowed in `in_scope[(found + 1)..]`), non-value kinds (`t.k != TY_INST && t.k != TY_TYPE`), `t.ptr != 0`, non-Java files, non-type symbols, anonymous/local classes, inaccessible types (unnamed package from named package, private cross-file, protected cross-package, package-private cross-package except implicitly `public static` interface members per JLS 9.5), partial type arguments, and unexpected outer type arguments.

### `engine/sem/java_val_resolve.blood` (`e8439fa1`)
- Constants: `VAL_LOCAL: u8 = 1`, `VAL_FOREACH: u8 = 2`, `VAL_TRY_RES: u8 = 3` (lines 12, 14, 16)
- `pub fn val_kind_ok(kind: u8) -> bool` (line 19)
- `pub fn val_ast_kind_matches(val_kind: u8, node_kind: u8) -> bool` (line 25; `VAL_TRY_RES` accepts `J_LOCAL` or `J_TRY`)
- `pub fn val_has_initializer(kind: u8, init_count: u32) -> bool` (line 33)
- `pub fn val_check_decl(kind: u8, declarators: u32, init_count: u32, array_dims: u32) -> Result<(), str>` (line 43)
- `pub fn val_check_init_expr(bare_kind: u8, is_null_lit: bool) -> Result<(), str>` (line 56; rejects `J_LAMBDA`, `J_MREF`, `J_ARRLIT`; allows `null`)
- `pub fn val_check_foreach_iterable(t: Ty) -> Result<(), str>` (line 67; rejects unknown, `&`, `null`, `void`, `TY_TYPE`, `W_MIXED`, and `W_LOWER` with `ptr != 0`)
- `pub fn val_check_site_state(missed_before: u32, missed_after: u32, doubt: bool, tired: bool) -> Result<(), str>` (line 81)
- `pub fn strip_top_capture(t: Ty) -> Ty` (line 96; clears top-level `W_LOWER` only on `TY_INST`/`TY_TYPE` with `ptr == 0`, `TY_VAR` with `r.file != NONE`, and builtins other than `&`/`null`/`void`; preserves unsafe captures so `Q.java_source_ty` refuses them)
- `pub fn val_effective_ty(raw_ty: Ty, is_null_lit: bool) -> Ty` (line 114; maps `is_null_lit` to `Ty.builtin("null")`, otherwise calls `strip_top_capture`)
- `pub fn Q.java_resolve_val_type(mut q: Q, raw_ty: Ty, at_file: u32, in_scope: [Ref]) -> Result<str, str>` (line 124; runs `strip_top_capture`, rejects `void` and `TY_TYPE` when `t.w == 0`, then delegates to `q.java_source_ty(t, at_file, in_scope, false, 0, true)`)

## 2. How `cli/lombok_val_rewrite.blood` (`a09bb01`) Consumes the Contract

- **Kind constants**: `VAL_LOCAL = 1u8`, `VAL_FOREACH = 2u8`, `VAL_TRY_RES = 3u8` match `langserve` verbatim.
- **`ValSite` fields**: `type_at: u32`, `type_end: u32`, `name_at: u32`, `kind: u8`, `has_final: bool` (0-based, exclusive-end byte offsets), matching the `78e4c21b` API doc.
- **Formatting & `final val`**: `val_replacement_text(has_final, ty)` returns `ty.clone()` when `has_final` is `true` and `"final $ty"` otherwise; `build_val_replacement(site, ty)` emits `(site.type_at, site.type_end, text)`.
- **Span validation**: `rewrite_val_sites(src, replacements)` checks `end <= src.len()`, `start <= end`, sorted non-overlapping `start >= prev_end`, and UTF-8 character boundaries (`(bs[pos] & 0xC0u8) != 0x80u8`), failing atomically with `.None` on any invalid span.
- **Multiline `lombok.\nval`**: `preserve_span_newlines` and `rewrite_val_sites` count LF, CRLF, and bare-CR breaks in `src[start..end]` and append any missing trailing breaks after `replacement`, inserting an extra `\r` if `out.ends_with("\r") && tail.starts_with("\n")` so terminators do not merge.
- **Generics, erasure, imports, shadowing**: `lombok_val_rewrite.blood` treats `ty` as an opaque already-resolved FQN string. It performs no erasure, import rewriting, or shadowing checks; those belong to `langserve` (`Q.java_source_ty` / `Q.java_resolve_val_type`) and `redeye` site discovery (`cli/lombok.blood`).
- **`PendingDelegate`**: retains `host_class` (JVM binary name), `field_name`, `type_spans`, `exclude_spans`, `ann_at`, `ann_line`, `insert_at` as a standalone contract mirror with no producer or consumer on `4b925efd`.

## 3. Mismatches and Gaps Blocking Direct Wiring

1. **Missing `java_frontend` query layer on `langserve` `4b925efd`**: `ValSite`, `ValTypeResult`, `JavaSession.java_val_types`, `Q.java_val_types`, and the `ValCtx` hooks in `engine/sem/scope.blood` (`Q.local_ty_at`, lines 424-429) and `engine/sem/java_check.blood` (`Q.jc_vars`, lines 2921-2974; `J_FOREACH`, lines 3013-3060) are not yet implemented. `@Delegate` query APIs are likewise absent.
2. **Caller must normalize `null` before `Q.java_resolve_val_type`**: `Q.java_resolve_val_type` does not accept `is_null_lit`; the caller must run `val_effective_ty(raw_ty, is_null_lit)` first.
3. **No `VAL_TRY_RES` `AutoCloseable` helper yet**: `java_val_resolve.blood` validates syntax/type denotability only; `AutoCloseable` assignability must be checked during `J_TRY` integration.
4. **`cli/lombok.blood` (`557d4f1:1496-1501`) site discovery gap**: `Un.rest()` unconditionally calls `u.no(f)` for any `lombok.val`/`lombok.var` token pair without separating `val` vs `var`, tracking `has_final`, identifying `VAL_LOCAL`/`VAL_FOREACH`/`VAL_TRY_RES`, recording `name_at`, or checking nested-class / type-parameter shadowing (`Un.full` only consults top-level `u.declared`).
5. **Phase ordering in `cli/typed.blood` (`557d4f1:813-818`)**: `compile_with_expand` runs `expand_units` (`unlombok`) *before* `s.check(jdk)`. Phase-2 `lombok.val` rewriting requires inferred types from a post-`check(jdk)` session pass before final codegen.
6. **Test-only lambda case**: `cli/lombok_val_rewrite_tests.blood` includes a synthetic rewrite test passing `"java.util.function.IntSupplier"` for `val fn = () -> 1;`, whereas `val_check_init_expr(J_LAMBDA, false)` rejects lambdas (matching Lombok `val` semantics).
7. **Binary `$` vs source `.` nested names**: `Q.java_source_ty` always emits `.`-separated source names (`pkg.Outer.Inner`). Tests in `cli/lombok_val_rewrite_tests.blood` pass escaped `$` (`"org.example.Outer$$Inner"`) only to verify verbatim copying in `val_replacement_text` and JVM binary naming in `PendingDelegate.host_class`.
8. **Minor helper nits in `langserve`**: `is_java_source_prim` includes `"void"` (rejected at top level in `java_resolve_val_type` and as array elements in `java_source_ty`, not explicitly inside generic arguments); `val_check_init_expr`'s `is_null_lit` parameter is currently unused (`let _ = is_null_lit`).
9. **Inline comments inside multiline spans**: `rewrite_val_sites` preserves line-break counts for `LineNumberTable` parity, not inline comments embedded inside `lombok /* c */ .\nval`; site discovery should refuse spans containing comments inside the qualified token chain.

## 4. Merge Compatibility

- `git merge-tree --write-tree 557d4f1 a09bb01` exits `0` cleanly (tree `f4586e6213f139f61f1cc0d6eb6fc4ea74383174`).
- Merge base is `f0fae6c1391aa1defe15c62ed11917e04bee1e34`.
- Zero file overlap: `a09bb01` only adds `cli/lombok_val_rewrite.blood` and `cli/lombok_val_rewrite_tests.blood`, while `557d4f1` edits `cli/lombok.blood` and `cli/typed.blood`.

## 5. Next Wiring Sequence

1. Land `Q.java_val_types` (with `ValCtx` hooks in `scope.blood` and `java_check.blood`, `val_effective_ty` normalization, and `AutoCloseable` check for `VAL_TRY_RES`) and re-export `ValSite`, `ValTypeResult`, and `JavaSession.java_val_types` from `java_frontend/` in `langserve`.
2. In `redeye`, collect `ValSite` entries (filtering out `var`, non-declaration positions, comment-bearing multiline spans, and shadowed `val`) in `cli/lombok.blood` without mutating unrelated `Un.rest()` refusals.
3. Add a post-`s.check(jdk)` phase-2 rewrite call in `cli/typed.blood` that invokes `JavaSession.java_val_types`, feeds `.Some(ty)` entries through `build_val_replacement` + `rewrite_val_sites`, and falls back to `javac` on any `.None` result or invalid span.
4. Keep `PendingDelegate` decoupled until `langserve` exposes a corresponding `@Delegate` query API.
