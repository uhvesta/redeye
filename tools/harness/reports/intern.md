# Interned Names & Types (`intern`) — Profile Analysis, Design & Patches

*(Early findings posted for coordination with `front`; will be updated with microbenchmark numbers, redeye build measurements, and byte-for-byte verification results.)*

## 1. Profile Breakdown (`df.sample`, 11,571 non-idle CPU samples)

### `Ty` / `Buf[Ty]` / `Str` refcount, copy, and drop overhead
| Symbol | Self | Self % | Inclusive | Incl % | Top Callers |
|---|---:|---:|---:|---:|---|
| `__blood_retain_t_Buf_Ty` | 170 | 1.47% | 564 | 4.87% | `ex_find -> retain JHit` (49), `same_in -> java_params_of` (46), `expr -> range_ty` (32), `ja_plain_call -> ja_hit` (29), `bases_of -> java_self` (20) |
| `__blood_drop_t_Buf_Ty` | 80 | 0.69% | 462 | 3.99% | `JPool.next_file -> drop Hit` (46), `Gen.bridges -> same_in` (39), `jattr_call -> ja_call` (26), `Gen.method -> jattr_method_desc` (25), `Gen.bridges -> Gen.bridged` (19) |
| `__blood_dispose_t_Buf_Ty` | 59 | 0.51% | 152 | 1.31% | `__blood_drop_t_Buf_Ty` (126) |
| `__blood_drop_t_Ty` | 49 | 0.42% | 150 | 1.30% | `dispose Buf_Ty` (59), `unary -> postfix` (17), `Gen.cname -> class_name` (9), `java_term -> unary` (9) |
| `std.rt.buf_copy_val_aligned` | 61 | 0.53% | 352 | 3.04% | `java_params_of -> retain Buf_Ty` (58), `retain Hit -> retain Buf_Ty` (24), `retain JHit -> retain Buf_Ty` (18) |
| `__blood_retain_t_Str` | 98 | 0.85% | 207 | 1.79% | `ja_desc -> jattr_binary` (57), `java_sig -> retain Ty` (19), `global -> retain Hit` (15) |
| `__blood_drop_t_Str` | 126 | 1.09% | 126 | 1.09% | `dispose Buf_Ty -> drop Ty` (55), `drop Hit -> drop Ty` (11) |
| `std.rt.str_clone_val` | 47 | 0.41% | 116 | 1.00% | `jattr_binary -> retain Str` (70, 0.60%!) |

### Hot `Ty` <-> `JTy` conversion and un-memoized `Ty` functions
| Symbol | Self | Self % | Inclusive | Incl % | Top Callers |
|---|---:|---:|---:|---:|---|
| `Q.jattr_ty` | 120 | 1.04% | 1236 | 10.68% | `jattr_call -> ja_call` (598), `Gen.load -> jattr_name` (139), `Gen.type_of` (180+) |
| `Q.ja_desc` | 55 | 0.48% | 357 | 3.09% | `Gen.cname -> class_name` (213, 1.84%), `jattr_method_desc` (134, 1.16%) |
| `Q.jattr_binary` | 112 | 0.97% | 219 | 1.89% | `class_name -> ja_desc` (104), `jattr_method_desc -> ja_desc` (52) |
| `Q.java_sig` | — | — | 249 | 2.15% | `jc_member` (63), `java_sym_ty` (27), `java_result` (24), `Gen.note_member` (17) |
| `Q.java_params_of` | — | — | 226 | 1.95% | `Gen.bridges -> same_in` (60), `jc_decl` (28), `java_seen` (21), `jattr_method_desc` (20) |
| `Q.jty_from` | 55 | 0.48% | 108 | 0.93% | `jattr_ty -> jc_ty_j` (35), `jty_list_from` (22), `java_choose_j` (12) |
| `Q.jty_to` | 89 | 0.77% | 101 | 0.87% | `Gen.type_of -> jattr_ty` (22), `Gen.cname -> class_name` (21), `jattr_name -> jattr_ty` (21) |
| `Q.java_erased` | 68 | 0.59% | 90 | 0.78% | `Gen.note_member` (28), `Gen.bridge -> erased` (14), `Gen.bridges -> same_in` (10) |

*(Side note outside `intern` scope: `hash_str` is 309 self = 2.67% of CPU, almost entirely from `redeye/gen` `mods_end` and `written_mods`.)*

## 2. Design: Keeping Types as `JTy` IDs (`u32`) on Hot Paths

`JPool` (`q.jt` in `engine/sem/java_ty.blood`) already interns Java types into 16-byte `Copy` `JTyNode`s addressed by `u32` IDs, with flat argument lists in `q.jt.lists`, and already provides `java_goes_j`, `java_sig_j`, `java_params_j` (currently `priv`), and `JPool.subst`.

The main remaining cost is **boundary churn** between `redeye/gen` + `java_attr.blood` and `JPool`:
1. **Descriptor & class-name formatting (`ja_desc` / `jattr_binary` / `jattr_method_desc` / `desc` / `class_name`)** (~3.5–4.0% of CPU):
   - `redeye/gen/gen.blood:class_name(q, t: u32)` already holds a `u32` `JTy` id, converts it to `Ty` (`jty_to`), formats `"L" + jattr_binary(r) + ";"` (cloning `str` out of `q.jt.bins`), drops `Ty`, then strips `L` and `;` by cloning another substring.
   - `Q.jattr_method_desc(r)` is un-memoized and calls `java_params_of(r)` (`Vec<Ty>` clone + drop) and `java_sig(r)` (`Ty` clone + drop) on every call, including repeated calls in `Gen.bridges`.
   - **Design**:
     - `Q.ja_binary_into(mut q: Q, r: Ref, mut o: str) -> bool` using `q.jt.bins.get_view(r)` so `ja_desc_j` appends directly without cloning `str`.
     - `Q.ja_desc_j(mut q: Q, id: u32, mut o: str, depth: u32) -> bool` + `Q.jattr_desc_j(mut q: Q, id: u32) -> Option<str>` with `JPool.desc_j_memo: Map<u32, str>`.
     - `Q.jattr_class_name_j(mut q: Q, id: u32) -> str` (fast path: `JK_INST` returns `jattr_binary(r)` directly; `JK_ARRAY` uses `jattr_desc_j`).
     - Expose `pub fn Q.java_params_j(mut q: Q, r: Ref) -> u32`.
     - Rewrite `Q.jattr_method_desc(mut q: Q, r: Ref)` to use `q.jt.mdesc_memo: Map<Ref, str>`, `java_params_j`, `java_sig_j`, and `ja_desc_j`.
2. **Erasure & Bridges (`java_erased_j`, `same_in`, `Gen.note_member`)** (~2.0–2.5% of CPU):
   - `Q.java_erased_j(mut q: Q, id: u32) -> u32` with O(1) fast path for primitives, `void`, `null`, 0-arg `JK_INST`, and `JK_INST` (dropping `list`), and memoization in `JPool.erased_j_memo: Map<u32, u32>` for `JK_VAR` / `JK_ARRAY` / `JK_INTER`.
   - Rewrite `redeye/gen/class.blood:same_in` to use `java_params_j(m)` and `java_params_j(s)` (zero `Vec<Ty>` copies), skip `java_self`/`java_as` when `java_arity(mh) == 0 && java_arity(sh) == 0`, and use `q.jt.subst` + `java_erased_j`.
   - Rewrite `redeye/gen/gen.blood:Gen.note_member` to iterate `java_params_j(r)` + `java_sig_j(r)` + `java_erased_j`.
3. **Attributed expression type ID path (`Q.jattr_ty_j` + `Gen.type_of`)** (~1.0–1.5% of CPU):
   - `Gen.type_of` calls `q.jattr_ty` (which computes `j = q.jc_ty_j(...)` and calls `q.jty_to(j)`), then calls `erased(q, ty)` (`java_erased` + `jty_erased`) to get back a `u32`.
   - **Design**: Add `pub fn Q.jattr_ty_j(mut q: Q, cx: Cx, mut a: JAttr, id: u32) -> u32` keeping `J_PAREN`, `J_LIT`, `J_CALL` (`this`/`super`), and the common `jc_ty_j` path in `u32` IDs without calling `jty_to`, falling back to `jty_from(jattr_ty(...))` for poly/inference cases. Update `Gen.type_of` to call `jattr_ty_j` + `java_erased_j`.
4. **Deferred / Coordination notes for `front`**:
   - `JCheck.hits` (`JHit.args: Vec<Ty>`) causes 0.62% CPU in `retain/copy Buf_Ty` via `ex_find` and `ja_hit`. Converting `JHit.args` to `u32` (`JPool.lists` id) or returning `view JHit` would remove it.
   - `JPool.jref_vals` stores `Hit` (with `Ty`); `JPool.next_file` spends 0.40% dropping `Hit`s. Using `JMemHit` (already `@derive(Copy)` in `java_ty.blood`) or storing `ty_id: u32` would eliminate this.
   - `Q.java_bases` / `Q.java_self` in `redeye/gen` (`bases_of`, `Gen.bridged`) allocates `Vec<Ty>` just to extract `b.r: Ref`. A `java_bases_refs(r: Ref) -> Vec<Ref>` (or reading `q.line(q.java_line(r))` directly) would save ~0.5% CPU.

## 3. Planned Patches (Top 3 Most Profitable Steps)
1. `01-desc-id-memo.patch`: `ja_binary_into`, `ja_desc_j` / `jattr_desc_j` + `desc_j_memo`, `jattr_class_name_j`, `pub java_params_j`, `jattr_method_desc` on IDs + `mdesc_memo`, and `redeye/gen` `desc` / `class_name`.
2. `02-erased-id-bridges.patch`: `java_erased_j` + `erased_j_memo`, `Gen.note_member` and `same_in` on `JTy` IDs.
3. `03-jattr-ty-j.patch`: `Q.jattr_ty_j` + `Gen.type_of` using `jattr_ty_j` and `java_erased_j`.

*(Microbenchmark and redeye measurements to follow.)*
