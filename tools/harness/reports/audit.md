# Redeye Static Performance Audit (`audit`)

Static code audit of `inc/gen/`, `inc/classfile/`, `inc/cli/typed.blood`, `inc/ir/`, and the hot functions in `incls/engine/sem/java*.blood` identified by the Dialogflow profile (`$REDEYE_WORK/gcj/prof/df.sample`).

**Profile baseline (`df.sample`):** 13,981 total samples (13,973 active, 8 idle; 2,405 in `__ulock_wait2`, leaving 11,568 active on-CPU samples). All percentages below are computed out of 13,973 active samples as reported by the call graph; where a function appears heavily in runtime helpers (`_tlv_get_addr`, `_platform_memmove`, `ls.hash_str`, `std.seek`, `std.Map.put`, `std.slice.partition_point`, `__blood_retain_t_Buf_Ty`, `__blood_drop_t_Buf_Ty`, `__blood_dispose_t_Buf_Ty`, `__blood_drop_t_Str`), those leaf counters attributed to the caller are cited directly.

All 40 findings below are ranked **best first** by estimated CPU instruction reduction on Dialogflow and similar real-world Java codebases, and every file/line claim has been verified directly in the source.

---

## Top 10 Findings (With `df.sample` Profile Counters)

### 1. Re-parsing the file and discarding `JCheck` caches between `q.check(d)` and `JAttr.of(d.clone())`
- **File & line:** `inc/cli/typed.blood:523-536`, `incls/engine/sem/java_attr.blood:34-42`, `incls/engine/sem/java_check.blood:76-130`
- **Profile counter (`df.sample`):** `JCheck.reset_for` = **216 inclusive** (1.55%); `java_tree_into` = **212 inclusive** (1.52%); `JAttr.of` = **177 inclusive** (1.27%); `JCheck.new` = **166 inclusive** (1.19%); `Q.jc_ty_j` = **812 inclusive** (5.81%) (recomputed during `gen` because `c.tys` was discarded); `Q.ex_find` = **125 inclusive** (recomputed because `c.hits` was cleared); `cli.typed_file` lines 523 & 535 = **51 self samples in `_platform_memmove`** (cloning `src` and `Doc`).
- **What happens:** `typed_file` clones `src` (`typed.blood:523`), opens `Doc`, and calls `q.check(d)` (`typed.blood:526`). Inside `java_deep`, `JCheck.reset_for` parses all tokens into `c.tree` (`java_tree_into`), populates `c.syms`, `c.vars`, `c.tys` (per-node type cache), `c.hits` (resolved calls), and `c.sams`, then `jc_return_scratch` clears `hits`/`sams` and stashes `c`. Eight lines later, `typed_file` calls `JAttr.of(d.clone())` (`typed.blood:535`), which clones the entire `Doc` (including `src`, `toks`, `locals`), calls `JCheck.new(d)` -> `JCheck.reset_for(d)` to **re-parse the entire file into a second `JTree`** and rebuild `c.syms` and `c.vars` from scratch, while starting with empty `c.tys` and `c.hits` so codegen has to recompute expression types and call resolutions.
- **How often:** Once per compiled `.java` file.
- **How to change it:** Add a `q.check_attr(move d) -> (Vec<Diag>, JAttr)` entry point that runs `java_deep` directly on `a.c`, retains `a.c.tree`, `a.c.syms`, `a.c.vars`, `a.c.tys`, and `a.c.hits` (without cloning `d`), and returns `a` to `typed_file` when there are no errors or `wants`. Also avoid cloning `src` in `typed_file:523` if `Doc` can borrow or share `w.x.files[fid].text`.
- **Correctness risk:** Low–medium. `jc_ty_j` entries in `c.tys` that depend on `q.lam_given` or had `q.doubt` must not be reused across incompatible contexts, and `JCheck` fields modified during checking (`fk`, `ret`, `class`, `method`, etc.) should be reset while keeping `tree`, `syms`, `vars`, and valid `tys`/`hits` entries.
- **Estimated gain:** **5–8% total CPU** (eliminates a full second parse, `Doc`/`src` `memmove`, `syms`/`vars` rebuild, and a large fraction of `jc_ty_j`/`ex_find` work during `gen`).

### 2. $O(S \cdot |file.syms|)$ and $O(M^2)$ supertype symbol scans and linear searches in `Gen.bridges` and `Gen.bridged`
- **File & line:** `inc/gen/class.blood:582-650` (`Gen.bridges`), `inc/gen/class.blood:662-676` (`same_in`), `inc/gen/class.blood:692-724` (`Gen.bridged`)
- **Profile counter (`df.sample`):** `Gen.bridges` = **1,013 inclusive** (7.25%), **102 self**; `same_in` = **207 inclusive** (1.48%) + **15 self in `__blood_drop_t_Buf_Ty`** + **16 in `_tlv_get_addr`**; `Gen.bridged` = **191 inclusive** (1.37%), **23 self** + **19 in `_tlv_get_addr`**.
- **What happens:** For every class, `Gen.bridges` walks every supertype `u in ups` and scans the **entire** `q.w.x.files[u.file].file.syms` array (`while i > 0`, `class.blood:614-617`), even though `u.file` (e.g., a large protobuf or JDK file) can contain thousands of symbols from unrelated classes. For every candidate method `s`, it linearly scans `own` (`class.blood:620`), linearly scans `seen` (`class.blood:637`, $O(M^2)$ over all inherited methods), and does linear `had.contains(key)` on a `Vec<str>` (`class.blood:627, 643`). When a collision occurs, `Gen.bridged` (`class.blood:692-724`) walks the entire superclass chain, recomputes `bridge_order(mut q, c, mut all)` for each superclass, and scans `0..file.syms.len()` again for every supertype in `all`.
- **How often:** Once per class (`bridges`); `bridged` up to once per inherited method collision per class.
- **How to change it:** (1) Restrict every symbol scan of type `u` to `u.sym + 1 ..` stopping at `z.start >= sy0.end` (as `java_decl.blood:1074` already does) or index methods by `(u, name_hash)` using `file.by_name`. (2) Group `own` and `seen` by `name_hash` (`Map<u32, Vec<...>>`) and change `had` from `Vec<str>` to `Set<str>` (or `(u32, u32)` hash pair). (3) Cache per-class bridge descriptors / supertype method sets so `bridged` does not re-walk `bridge_order` and re-scan `file.syms`.
- **Correctness risk:** Low. Bridge emission order depends on the outer `for u in ups` and descending `i` order; keeping that outer order while indexing `own`/`seen`/`had` by hash preserves byte-for-byte output.
- **Estimated gain:** **4–6% total CPU**.

### 3. Re-hashing constant modifier and keyword strings via `langserve.hash_str` inside per-token loops (`written_mods`, `mods_end`, etc.)
- **File & line:** `inc/gen/gen.blood:279-285` (`written_mods`), `inc/gen/anno.blood:73-84` (`mods_end`), plus `gen.blood:515, 589`, `class.blood:64, 619`, `expr.blood:535, 702`, `level.blood:19-20, 31, 36, 44, 48, 50`
- **Profile counter (`df.sample`):** `ls.hash_str` = **309 self samples** (2.21% of all CPU, #6 top self function overall), of which **138** come from `written_mods` (`gen.blood:273/283`), **151** from `mods_end` (`anno.blood:79-81`), **7** from `Gen.method`, **7** from `Gen.call`, **3** from `names_ctor` — **94%+ of all `hash_str` CPU in the entire compiler**. Total inclusive: `mods_end` = **247** (1.77%, 85 self); `written_mods` = **150** (1.07%, 12 self).
- **What happens:** `written_mods` iterates every token in `[a, b)` and loops over all 11 entries of `MODS`, calling `langserve.hash_str(m.0)` at runtime on every iteration (11 FNV-1a string hashes per modifier token). `mods_end` does the same for all 11 `MODS` plus `"default"`, `"sealed"`, and `"non"` (14 `hash_str` calls per identifier token). `hash_str` is not const-evaluated by Blood here.
- **How often:** On every class, field, method, parameter, and local declaration (often multiple times per declaration; see #26).
- **How to change it:** Precompute `const H_PUBLIC: u32 = ...` (or a `const MOD_HASHES: [(u32, u16); 11]`, or `langserve.hash(b"public")` compile-time constants matching `langserve`'s `KW_*`/`JV_*` constants) and dispatch with a `match h { ... }` or integer comparison.
- **Correctness risk:** Negligible — exact same `u32` hash values, zero behavioral change.
- **Estimated gain:** **2.5–3.5% total CPU**.

### 4. Uncached `Q.jattr_method_desc` for source members and deep-cloning `Vec<Ty>` / `Ty` in `Q.java_params_of` and `Q.java_sig`
- **File & line:** `incls/engine/sem/java_attr.blood:1596-1607` (`jattr_method_desc`), `incls/engine/sem/java.blood:2046-2058` (`java_sig`), `incls/engine/sem/java.blood:2094-2158` (`java_params_of`)
- **Profile counter (`df.sample`):** `Q.jattr_method_desc` = **295 inclusive** (2.11%, 30 self) + **28 self in `__blood_dispose_t_Buf_Ty`**; `Q.java_sig` = **242 inclusive** (1.73%) + **62 self in `std.seek`** + **21 in `__blood_retain_t_Buf_Ty`** + **19 in `__blood_retain_t_Str`**; `Q.java_params_of` = **226 inclusive** (1.62%) + **50 self in `_tlv_get_addr`** + **32 in `std.seek`** + **14 in `_platform_memmove`** + **12 in `__blood_retain_t_Buf_Ty`**.
- **What happens:** (1) `jattr_method_desc(r)` has a fast path for `class_facts` (jar classes), but for source members it is **not cached**: every call in `bridges`, `bridged`, `member`, `call`, `fields`, `method`, `sig_method` calls `q.java_params_of(r)` and `q.java_sig(r)`, runs `ja_desc` on every type, builds a fresh `str`, and drops the cloned `Vec<Ty>` (`__blood_dispose_t_Buf_Ty`: 28 samples at line 1604). (2) `q.psigs.lookup(r)` in `java_params_of` and `q.sigs.lookup(r)` in `java_sig` **deep-clone** `Vec<Ty>` and `Ty` on every hit, triggering `_tlv_get_addr` + `_platform_memmove` + `retain/dispose_t_Buf_Ty` even when callers only read the types.
- **How often:** `jattr_method_desc` on every method/field declaration, every call/field bytecode instruction, and every bridge check; `java_sig` and `java_params_of` hundreds of times per class.
- **How to change it:** (1) Memoize `jattr_method_desc(r)` in `q.jt` (e.g. `Map<u64, str>` keyed by `jref_key(r)`, just like `q.jt.bins`). (2) Use `q.psigs.get_view(r)` / `q.sigs.get_view(r)` inside `jattr_method_desc` and other read-only callers, or provide `java_params_j(r) -> u32` (using the `JPool` list ID that `java_psig_meta` already computes!) and `java_sig_j(r) -> u32` (which already exists at `java_over.blood:1429`!).
- **Correctness risk:** Low — `jattr_method_desc` depends only on `r` (when `q.missed` does not increase).
- **Estimated gain:** **2.5–4% total CPU**.

### 5. Redundant `Q.jattr_const` calls across `Gen.early`, `Gen.expr`, and `Gen.value`, plus two `Map.put`s for every non-constant node
- **File & line:** `incls/engine/sem/java_attr.blood:1371-1379` (`jattr_const`), `inc/gen/homes.blood:113-152` (`Gen.early`), `inc/gen/expr.blood:116, 170` (`Gen.expr` -> `Gen.value`)
- **Profile counter (`df.sample`):** `Gen.homes` = **312 inclusive** (2.23%); `Gen.early` = **305 inclusive** (2.18%, 42 self); `Q.jattr_const` = **255 inclusive** (1.82%, **372 total stack**), **54 self in `std.seek`**, **19 self in `std.Map.put`**; `Q.ja_const` = **159 inclusive** (**297 total stack**).
- **What happens:** (1) `jattr_const` does `a.konst.lookup(id)`, then `a.konst.insert(id, .Unknown)`, calls `ja_const`, and then `a.konst.insert(id, v)` **even for AST node kinds that can never be constant** (`J_CALL`, `J_NEW`, `J_INDEX`, `J_ASSIGN`, `J_THIS`, `J_LAMBDA`, etc.). Every non-constant expression pays 1 lookup + 2 map inserts and bloats `a.konst` with `.None`. (2) `Gen.expr` (`expr.blood:116`) calls `jattr_const(id)`, and when it returns `.None`, calls `Gen.value(id)` (`expr.blood:135`), which **immediately calls `jattr_const(id)` again** (`expr.blood:170`) on the exact same node! (3) `Gen.early` (`homes.blood:113-152`) walks the entire class AST before codegen and calls `jattr_const` on every `J_NAME`, `J_FIELD`, `J_IF`, and `J_COND` (even for local variables and non-final fields).
- **How often:** Every expression in every method (2–3× per expression).
- **How to change it:** (1) In `jattr_const`, check `n.k` **before** touching `a.konst`: return `.None` immediately for any node kind other than `J_LIT`, `J_PAREN`, `J_UN`, `J_BIN`, `J_COND`, `J_CAST`, `J_NAME`, `J_FIELD`; and handle `J_LIT` without inserting `.Unknown` first. (2) Add a `value_non_const` (or pass a `checked_const: bool`) from `Gen.expr` to `Gen.value` so `jattr_const` is not called twice. (3) In `Gen.early`, skip `J_NAME` when it's a local variable that isn't `final` (check `a.c.vars`).
- **Correctness risk:** Low — JLS §15.29 constant expressions can only have those 8 node kinds; `J_LIT` cannot recurse.
- **Estimated gain:** **2–3% total CPU**.

### 6. `jty_to` + `java_erased` heap round-trips and thrown-away strings in `erased`, `desc`, `class_name`, `Gen.cname`, `Gen.note_member`, and `Gen.owner`
- **File & line:** `inc/gen/gen.blood:195-198` (`erased`), `gen.blood:217-249` (`desc`, `class_name`, `Gen.cname`, `Gen.note_member`), `inc/gen/expr.blood:553-562` (`Gen.owner`), `incls/engine/sem/java_ty.blood:860-895` (`jty_to`), `incls/engine/sem/java_attr.blood:1569-1590` (`ja_desc`)
- **Profile counter (`df.sample`):** `Gen.cname` = **440 inclusive** (3.15%, 28 self); `Gen.owner` = **325 inclusive** (2.33%); `gen.class_name` = **320 inclusive** (2.29%) + **14 self in `_platform_memmove`**; `Gen.note_member` = **241 inclusive** (1.72%); `Q.ja_desc` = **357 inclusive** (2.55%, 55 self) + **39 in `_tlv_get_addr`** + **13 in `_platform_memmove`**; `Q.jty_to` = **101 inclusive, 89 self**; `Q.java_erased` = **64 self**.
- **What happens:**
  1. `erased(q, t)` (`gen.blood:195-198`) calls `q.java_erased(t)` (allocating a new `Ty`, cloning `name` and array `Vec<Ty>`) only to immediately pass it to `q.jty_erased(e)` and drop it. For `TY_INST`, `TY_TYPE`, and primitives, `jty_erased(t)` already erases directly without allocating `Ty`.
  2. `desc(q, t: u32)` (`gen.blood:217-220`) converts an interned `JTy` ID `t: u32` **back into a heap `Ty`** via `q.jty_to(t)` only to format it in `q.jattr_desc(ty)` and drop it!
  3. `Gen.note_member` (`gen.blood:245-249`) calls `let _ = g.cname(mut q, e)` for every parameter and return type of every field/method used — building and slicing the full descriptor string **and throwing it away**, even for primitives and top-level classes where `holder(q, r).sym == NONE`!
  4. `Gen.owner` (`expr.blood:553-562`) always computes `erased` and `g.cname(mut q, h)` for `home` (allocating a string) just to check `if at == "java/lang/Object" && !iface`, instead of comparing `home == q.java_lang("Object").r`.
  5. `g.mentioned` (`gen.blood:79`) is a `Map<str, Ref>`, forcing `cname` to clone strings to check/insert instead of keying by `Ref` (`u64`) and formatting only when emitting `InnerClasses`.
- **How often:** Every field access, method call, cast, and type emission in codegen.
- **How to change it:** (1) Fast-path `erased` to call `q.jty_erased(t)` directly unless `t.k == TY_VAR || t.is_b("&") || t.is_b("array")`. (2) Write `q.jattr_desc_j(t: u32)` directly over `q.jt.nodes[t]` (and memoize `JTy -> str` on `q.jt`). (3) In `note_member`, unwrap arrays on `q.jt.nodes` and only call `g.settled` + insert into `mentioned` when `x.k == JK_INST && holder(q, r).sym != NONE` (no string built at all for primitives/top-level classes!). (4) In `Gen.owner`, compare `home == q.java_lang("Object").r` directly before calling `cname`.
- **Correctness risk:** Low — pure refactoring of type-ID-to-string conversion and `mentioned` tracking.
- **Estimated gain:** **2–3% total CPU**.

### 7. Recomputing `q.enclosing` and cloning `Hit` on every `Q.java_ref` cache hit
- **File & line:** `incls/engine/sem/java.blood:4538-4597` (`Q.java_ref`), `incls/engine/sem/java.blood:4520-4536` (`Q.java_ref_absent`)
- **Profile counter (`df.sample`):** `Q.java_ref` = **1,716 inclusive** (12.28%), **112 self** + **14 in `__blood_retain_t_Str`**; `Q.enclosing` = **84 self samples** (0.60%, #27 top self function overall).
- **What happens:** On every cache hit in `q.jt.jref_idx[i]` (`java.blood:4550` and `4530`), `java_ref` and `java_ref_absent` call `q.enclosing(cx.file, cx.toks[i].at)` (which binary-searches `enc_starts`/`enc_ends`) instead of storing `at_sym` in the `jref_vals` cache entry (unlike `q.range_at` at `java.blood:4326`, which already caches `sym`). Additionally, `java_ref` always returns `q.jt.jref_vals[si].0.clone()` (cloning `Hit.ty` and `Hit.more`) even when callers only inspect `def`/`r`/`local`/`weak`/`vague`/`ambig`.
- **How often:** Every identifier resolution in `java_check`, `java_attr`, and `java_throw` (tens of thousands of times per module).
- **How to change it:** Store `at_sym: u32` in the `jref_vals` tuple (computed once on cache miss at line 4561) and restore `q.at_sym = q.jt.jref_vals[si].4` on hit. Add a `java_ref_info(cx, i)` or return a `view Hit` for callers that don't need an owned copy of `Hit.ty`/`Hit.more`.
- **Correctness risk:** Negligible — `q.enclosing(cx.file, cx.toks[i].at)` is a pure function of `(cx.file, i)` and `jref_vals` is already per-file.
- **Estimated gain:** **1.5–2.5% total CPU**.

### 8. Repeated full supertype symbol scans and $O(M^2)$ linear method matching in `Q.jc_decl`
- **File & line:** `incls/engine/sem/java_decl.blood:1053-1115, 1380-1440` (`Q.jc_decl`)
- **Profile counter (`df.sample`):** `Q.jc_decl` = **350 inclusive** (2.50%), **123 self samples** (0.88%, **#14 top self function overall** — specifically 23 self at line 1410 and 19 self at line 1076).
- **What happens:** Inside `jc_decl`, for every class with both a superclass and superinterfaces (every generated protobuf message and builder class in Dialogflow!), multiple separate sections (`1053-1115` and `1380-1440`) walk all `nkin2` supertypes `sup_r` and scan `sup_r.sym + 1 .. sfn`, repeatedly indexing `q.w.x.files[sup_r.file.to_u64()].file.syms[j]` in the inner loop. Then `1087-1109` runs an $O(|if\_ms| \times (|cls\_ms| + |own\_m\_refs|))$ triple linear scan over `cls_ms` and `own_m_refs`, and `1428-1438` runs an $O(|if\_ms|^2)$ nested loop over `if_ms`.
- **How often:** Once per class/interface declaration.
- **How to change it:** (1) Hoist `let syms = q.w.x.files[sup_r.file.to_u64()].file.syms.view_of()` out of the inner `for j` loop. (2) Index `cls_ms`, `own_m_refs`, and `if_ms` by `name_hash` (`Map<u32, Vec<...>>`) so matching methods only compare methods sharing the same name hash instead of scanning all methods linearly. (3) Fuse the repeated supertype method collection passes in `jc_decl` into a single pass per class.
- **Correctness risk:** Low — grouping by `sy.h` is an exact pre-filter for the existing `cp.2 == im_h` / `b.3 == a.3` checks.
- **Estimated gain:** **1.5–2.5% total CPU**.

### 9. Heap-allocating `Vec<u32>` via `kids(a, n)` on every AST node in `gen/`
- **File & line:** `inc/gen/gen.blood:188-192` (`kids`), called at `stmt.blood:17, 37`, `expr.blood:169, 405, 487, 700`, `level.blood:28`, `switch.blood:86`, `gen.blood:330, 337, 340`, `local.blood:35`, `reach.blood:94`
- **Profile counter (`df.sample`):** `gen.kids` = **110 inclusive** (0.79%), **54 self**, plus **39 self samples in `_tlv_get_addr`** (#3 caller of `_tlv_get_addr` in the entire profile!), plus `buf_free_bytes` on drop.
- **What happens:** `kids(a, n)` allocates a fresh heap `Vec<u32>` with `Vec.with_capacity(n.n)` and copies all child IDs from `a.c.tree.kids` — even for leaf nodes (`n.n == 0`) or 1–2 child nodes, and even in read-only passes (`survey`, `no_newer`, `find_maps`, `find_trails`, `number`) where `a.c.tree` is never mutated (`a.c.tree.kid(n, i)` is an O(1) array index!).
- **How often:** Once or more for every AST node visited across 6+ passes in `gen/`.
- **How to change it:** (1) In all read-only passes (`survey`, `no_newer`, `find_maps`, `find_trails`, `number`) and wherever `a.c.tree` is not mutated, index `a.c.tree.kid(n, i)` directly (zero allocation). (2) In `stmt`, `value`, `cond`, `call`, `compare`, index `a.c.tree.kid(n, i)` directly (note `a.c.tree` is immutable throughout `gen/` — `mut a` only mutates `a.konst`/`a.inf`/`a.c.tys`, never `a.c.tree.kids`!).
- **Correctness risk:** Very low — `a.c.tree` is never modified during `Gen.file`.
- **Estimated gain:** **1–1.5% total CPU**.

### 10. Cloning the entire `ClassFacts` table in `inner_flags` (`lookup` vs `get_view`) and cloning serialized `fields`/`methods`/`attrs` byte vectors in `Gen.nesting`
- **File & line:** `inc/gen/class.blood:24` (`inner_flags`), `inc/gen/class.blood:353-355` (`Gen.nesting`), `inc/gen/anno.blood:885` (`package_info`), `inc/gen/module.blood:135` (`module_info`)
- **Profile counter (`df.sample`):** `gen.inner_flags` = **81 inclusive** (0.58%), of which **43 self samples are in `_platform_memmove`** (**#2 single caller of `_platform_memmove` in the entire compiler!**); `Gen.nesting` = **337 inclusive** (2.41%).
- **What happens:**
  1. `class.blood:24` writes `if q.w.class_facts.lookup(r.file) is .Some(t)` instead of `get_view(r.file)`. `Map.lookup` **deep-clones the entire `ClassFacts` struct** (every symbol's fact entry and text buffer for that jar class file!) just to read one `u32` `x.flags`! (By contrast, `level.blood:6` and `class.blood:703` correctly use `get_view`.)
  2. `class.blood:353-355` writes `for b in [g.w.fields.bytes.clone(), g.w.methods.bytes.clone()]` and `g.w.attrs.bytes.clone().view_of()`, **cloning the entire serialized bytecode and metadata of every class** just to scan it read-only in `row_members` and `row_attrs`!
- **How often:** `inner_flags`: once per nested class row per class file; `Gen.nesting`: once per emitted `.class` file.
- **How to change it:** (1) Change `q.w.class_facts.lookup(r.file)` to `q.w.class_facts.get_view(r.file)` at `class.blood:24`. (2) Pass `g.w.fields.bytes.view_of()`, `g.w.methods.bytes.view_of()`, and `g.w.attrs.bytes.view_of()` directly (or split `g.w` borrow from `g.mentioned`/`g.nest_named` by passing `g.w.cp` or refactoring `row_members`/`row_attrs` to not borrow `mut g.w.fields`/`methods`/`attrs`).
- **Correctness risk:** Negligible — `row_members` and `row_attrs` never modify `fields.bytes`, `methods.bytes`, or `attrs.bytes`.
- **Estimated gain:** **1–1.5% total CPU**.

---

## Findings 11–40

### 11. `Q.ex_find` double-clones `JHit` (including `args: Vec<Ty>`) on cache hit and re-looks up immediately after insert
- **File & line:** `incls/engine/sem/java_throw.blood:36-45` (`Q.ex_find`), `46-54` (`JCheck.met`)
- **Profile counter (`df.sample`):** `Q.ex_find` = **125 inclusive**, **38 self in `__blood_retain_t_Buf_Ty`** (28 at L37, 10 at L44 — **#1 caller of `__blood_retain_t_Buf_Ty` in the entire profile!**); `JCheck.met` = **25 self in `std.Map.put`** (#1 caller of `Map.put`!).
- **What happens:** Line 37 writes `if c.hits.lookup(id) is .Some(h) { return h.clone() }` — `Map.lookup` already returns a cloned `JHit`, so `.clone()` clones `args: Vec<Ty>` and `others: Vec<Ref>` a **second** time. On miss, line 42 inserts a `JHit` in `c.met(id, h, ...)`, then line 44 immediately does `c.hits.lookup(id)` + `.clone()` — another hash lookup and **two more clones**!
- **How often:** Every call and `new` expression in `java_throw`, `ja_call`, and `ja_hit`.
- **How to change it:** Return `h` directly from `lookup` (or `get_view` + single `.clone()`), and have `c.met` construct the `JHit`, insert `jh.clone()`, and return `jh` directly (zero re-lookup, one clone instead of three).
- **Correctness risk:** Negligible.
- **Estimated gain:** **0.8–1.2% total CPU**.

### 12. `Q.ja_hit` clones `java_self(own)` (allocating `Vec<Ty>`) just to check `.args.len() > 0`, and double-clones `h.args` on cache hit
- **File & line:** `incls/engine/sem/java_infer.blood:439, 458, 472, 488` (same anti-pattern in `inc/gen/debug.blood:26, 35`, `inc/gen/anno.blood:673`, `inc/gen/sig.blood:45, 139`)
- **Profile counter (`df.sample`):** `Q.ja_hit` = **212 inclusive** (1.52%), **19 self in `_tlv_get_addr`**, **10 in `__blood_retain_t_Buf_Ty`**; `Q.java_self` = **17 self in `__blood_retain_t_Buf_Ty`**.
- **What happens:** Line 439 does `if a.inf.hits.lookup(id) is .Some(h) { return JHit { r: h.r, args: h.args.clone(), ok: true } }` — `lookup` already cloned `h.args`, so `h.args.clone()` clones it a second time. Lines 458, 472, and 488 call `q.java_self(own).args.len() > 0` (or `== 0`), which looks up `self_ty_memo` and deep-clones `Ty` + `Vec<Ty>` solely to test whether `own` has type parameters — when `q.w.x.sym(own).tparams.len > 0` is a single `u32` field read!
- **How often:** On every method call in `ja_hit` and every generic signature/debug check.
- **How to change it:** Move `h.args` instead of cloning on line 439; replace `q.java_self(r).args.len() > 0` with `q.w.x.sym(r).tparams.len > 0` (and `q.java_self(r).args.len()` with `q.java_arity(r)` where the exact count is needed).
- **Correctness risk:** Negligible — `java_self` only has non-empty `args` when `y.tparams.len > 0` (`java.blood:567`).
- **Estimated gain:** **0.8–1.2% total CPU**.

### 13. `asserts` / `has_assert` runs 3× per class and calls `settled`/`jattr_const` on every `if` even when the file has no `assert`
- **File & line:** `inc/gen/assert.blood:7-22`, called at `inc/gen/gen.blood:334` (`find_trails`), `inc/gen/class.blood:161` (`class`), `inc/gen/gen.blood:755` (`clinit`)
- **Profile counter (`df.sample`):** `has_assert` = **122+ total stack samples**; `Gen.find_trails` = **508 inclusive** (3.64%).
- **What happens:** `asserts` walks the entire AST of a class **three separate times** (`find_trails`, `class`, and `clinit`), even when the file contains zero `J_ASSERT` nodes. Inside `has_assert`, for every `J_IF` statement in the class, it calls `settled(mut q, cx, mut a, kid(n, 0))` -> `jattr_const(...)` before even knowing if either branch contains a `J_ASSERT`.
- **How often:** 3 full class-AST traversals per class (every `if` condition checked 3×).
- **How to change it:** Record `g.has_asserts: bool` during `Gen.survey` (checking `n.k == J_ASSERT`) and return `false` immediately from `asserts` when `!g.has_asserts`. Even when true, cache the per-class boolean in `g.class_asserts` so it is computed at most once per class, and in `has_assert` only call `settled` on a `J_IF` if a cheap syntactic check finds a `J_ASSERT` in its branches.
- **Correctness risk:** Negligible.
- **Estimated gain:** **0.8–1.2% total CPU**.

### 14. `Gen.find_maps` walks every AST node in every file and calls `jattr_const` on every `if`/`?:`/`&&`/`||` even with zero `J_SWITCH` nodes
- **File & line:** `inc/gen/gen.blood:295`, `inc/gen/switch.blood:75-117`
- **Profile counter (`df.sample`):** `Gen.find_maps` = **71 inclusive** (**89 total stack samples**).
- **What happens:** `Gen.file` unconditionally calls `g.find_maps` on the file root. `find_maps` allocates `kids(a, n)` at every single AST node in the file and calls `q.jattr_const` on every `J_IF`, `J_COND`, `&&`, and `||` — even if the file contains zero `J_SWITCH` statements (or only `int`/`String` switches).
- **How often:** Every AST node of every file.
- **How to change it:** Record `g.has_switch: bool` during `Gen.survey` and skip `find_maps` completely when `!g.has_switch`. Even when true, only call `jattr_const` on `J_IF`/`J_COND`/`&&`/`||` if a `J_SWITCH` exists inside that subtree (or lazily only when a non-local enum `switch` is actually found).
- **Correctness risk:** Negligible.
- **Estimated gain:** **0.6–0.9% total CPU**.

### 15. `Gen.find_lambdas` walks every class AST with zero lambdas/mrefs, and `lambdas_in` clones `g.ref_name` on every AST node
- **File & line:** `inc/gen/class.blood:156`, `inc/gen/lambda.blood:9-44`
- **Profile counter (`df.sample`):** `Gen.find_lambdas` = **61 inclusive**; `Gen.lambdas_in` = **73 total stack samples**; `Gen.find_lambdas` = **13 self in `std.bytes.to_str`**.
- **What happens:** `Gen.class` unconditionally calls `g.find_lambdas` for every class even when the file has zero `J_LAMBDA` and `J_MREF` nodes. Worse, `Gen.lambdas_in` (`lambda.blood:42`) executes `let was = g.ref_name.clone()` on **every single AST node** in the class (even when `made` is false, which is 99.9% of nodes), and `find_lambdas` clones the method/field name `from`/`g.ref_name` for every member before knowing if any lambda exists inside it.
- **How often:** Every AST node of every class.
- **How to change it:** Record `g.has_lambdas: bool` during `Gen.survey` (checking `n.k == J_LAMBDA || n.k == J_MREF`) and skip `find_lambdas` when false. In `lambdas_in`, only save/clear/restore `g.ref_name` inside `if made { ... }`.
- **Correctness risk:** Negligible.
- **Estimated gain:** **0.5–0.8% total CPU**.

### 16. `Gen.no_newer` allocates `kids` for every AST node, runs dead `< 61` checks on Java 17+ targets, and scans `cx.toks` twice
- **File & line:** `inc/gen/level.blood:12-60, 90-104`
- **Profile counter (`df.sample`):** `Gen.no_newer` = **80 inclusive** (0.57%), **33 self**.
- **What happens:** (1) Line 28 executes `let ks = kids(a, n)` unconditionally for every AST node in the file, even though `ks` is only used in 4 rare node kinds. (2) Redeye's native compiler only accepts Java 17–25 (`typed.blood:71`, `level >= 61`), yet `no_newer` runs `written_mods(cx, n.a, n.t)` (11 `hash_str` calls per token!) on every `J_METHOD` only to set `least = 53`, and checks `J_TYPE`/`J_NEW`/`J_TRY`/`J_YIELD`/`J_CLASS` for `least <= 60` which can never fail when `level >= 61`. (3) `unnamed` (`level.blood:90`) scans `0..cx.toks.len()` and then `no_newer` (`level.blood:18`) scans `0..cx.toks.len()` again, calling `hash_str("SafeVarargs")` and `hash_str("sealed")` on every identifier token.
- **How often:** Every token and every AST node of every file.
- **How to change it:** Fuse `unnamed`'s token scan with `no_newer`'s token loop (and skip `SafeVarargs`/`sealed`/text-block checks when `level >= 61`). Guard all `least <= 60` branches with `if level < 61`, remove the unconditional `kids(a, n)`, and precompute keyword hashes.
- **Correctness risk:** Negligible — exact same rejection conditions for every `level`.
- **Estimated gain:** **0.5–0.8% total CPU**.

### 17. `Q.java_unasked` hashes and probes `q.w.jar_classes` even when `q.w.jar_at` is empty
- **File & line:** `incls/engine/sem/java.blood:364-374`
- **Profile counter (`df.sample`):** `Q.java_unasked` = **37 self samples in `std.seek`** (#6 top caller of `std.seek` in the entire profile!).
- **What happens:** `java_unasked` calls `q.w.jar_classes.lookup(class_key(ph, h))` before checking `q.w.jar_at.len()`. In `redeye` (and any single-module workspace), `q.w.jar_at` is empty, so `n >= q.w.jar_at.len()` is always true and the expensive hash lookup in the massive `jar_classes` map is 100% wasted work.
- **How often:** On every `java_find` call when `q.w.jars_known` is true.
- **How to change it:** Add `if q.w.jar_at.is_empty() { return false }` as the very first line of `Q.java_unasked`.
- **Correctness risk:** Zero — `n >= 0` is always true when `jar_at` is empty.
- **Estimated gain:** **0.4–0.6% total CPU**.

### 18. `Q.java_type_at` builds strings and calls `java_class` on every package prefix for qualified types
- **File & line:** `incls/engine/sem/java.blood:5109-5135`
- **Profile counter (`df.sample`):** `Q.java_type_at` = **580 inclusive** (4.15%), **85 self** + **25 self in `std.bytes.to_str`**.
- **What happens:** For every qualified type (e.g., `com.google.protobuf.GeneratedMessageV3`, ubiquitous in generated protobufs), `java_type_at` builds `dotted` one segment at a time via `std.text.from_utf8_lossy` + `dotted.push` and calls `q.java_class(dotted, cx.file)` on every prefix (`com.google`, `com.google.protobuf`, ...), which re-hashes `dotted` from byte 0 on each step and probes `find_memo`/`java_tops`/`jar_classes` for package names that are never classes.
- **How often:** Every qualified type reference in declarations, casts, `new`, `instanceof`, and signatures.
- **How to change it:** Skip `java_class` while the segment starts with a lowercase ASCII letter (`a..z`) and another `.` follows (only probing once a segment starts with `A..Z`, falling back to full scan only if that fails), and accumulate incremental `(pkg_hash, seg_hash)` integers directly from `cx.src` bytes instead of allocating `dotted` via `from_utf8_lossy` on every segment.
- **Correctness risk:** Low — fallback handles rare lowercase class names.
- **Estimated gain:** **0.5–0.8% total CPU**.

### 19. `Gen.row_attrs` / `row_pool` / `row_class` / `slot_text` allocate a UTF-8 `str` for every CP entry and attribute name
- **File & line:** `inc/gen/anno.blood:938-972, 1019-1056`
- **Profile counter (`df.sample`):** `row_members` = **99 inclusive**; `row_pool` = **92 inclusive**; `row_text` = **86 inclusive**; `row_type` = **78 inclusive**; `row_slot` = **77 inclusive**.
- **What happens:** `Gen.slot_text` calls `std.text.from_utf8_lossy(g.w.cp.text_of(g.w.cp.constant_at(slot)))`, allocating a heap `str` on every single constant pool entry, every class constant in `row_class` (just to check `s.contains("$")`), and every attribute header in `row_attrs` (just to compare `name == "Code"`, `"Signature"`, `"StackMapTable"`, `"LineNumberTable"`, etc. in a 16-branch `if/else` chain).
- **How often:** Once per constant pool entry, every field/method, and every attribute of every emitted class.
- **How to change it:** (1) Check for `'$'` directly on the `[u8]` slice returned by `g.w.cp.text_of(...)` before allocating any `str`. (2) In `row_attrs`, compare the raw `[u8]` slice with `std.bytes.eq(raw, b"Code")` (or compare the `u16` CP slot against the interned slot of `"Code"`, `"Signature"`, etc. cached per class!).
- **Correctness risk:** Negligible.
- **Estimated gain:** **0.5–0.8% total CPU**.

### 20. `Gen.bridge_marks` re-lexes and re-parses the entire target source file twice for every cross-file bridge
- **File & line:** `inc/gen/anno.blood:218-235`
- **Profile counter (`df.sample`):** `Gen.bridge_marks` = **116 inclusive** (0.83%).
- **What happens:** When a class generates a bridge to a method `r` declared in another source file (`r.file != cx.file` and not external), `bridge_marks` runs:
  `let b = langserve.JAttr.open(r.file, s.clone()); let d = langserve.Doc.open(r.file, .Java, s)`
  This clones the entire source text, lexes it **twice**, parses the entire AST from scratch, and linearly scans all `b.c.tree.nodes` — **repeated for every single bridge** to that file!
- **How often:** Once per bridge method whose target is in another source file (very common in multi-file class hierarchies).
- **How to change it:** Reuse `q.ja_other(r.file)` (which `langserve` already caches in `q.jt.others`!) and use `b.d.cx()` instead of opening a second `Doc.open`! And look up the method node via a cached offset->node map instead of scanning all nodes.
- **Correctness risk:** Low — `q.jt.others` already caches `JAttr` for other source files (used in `jattr_field_const`).
- **Estimated gain:** **0.5–0.8% total CPU** (much higher on projects with deep cross-file generic inheritance).

### 21. `Gen.free_shape` calls `q.jattr_binary` on every instance method call just to check for `MethodHandle` / `VarHandle`
- **File & line:** `inc/gen/expr.blood:729, 792-798`
- **Profile counter (`df.sample`):** `Gen.call` = **1,888 inclusive** (13.51%); `Q.jattr_binary` = **219 inclusive, 112 self** + **22 in `_tlv_get_addr`**.
- **What happens:** On **every single** non-static method call with a receiver (`from == 1 && !is_static`), `Gen.call` calls `g.free_shape(mut q, c.r)`, which calls `q.jattr_binary(parent)` (map lookup + `str` clone!) just to check `own != "java/lang/invoke/MethodHandle" && own != "java/lang/invoke/VarHandle"`.
- **How often:** Every instance method call in every method body.
- **How to change it:** Check `y.flags & S_NATIVE != 0 && y.pmax == 255u8` first (all JLS §15.12.3 signature-polymorphic methods are `native` varargs!), or compare the parent `Ref` against cached `Ref`s for `MethodHandle` and `VarHandle` (two integer comparisons, zero map lookups, zero string clones).
- **Correctness risk:** Negligible — signature-polymorphic methods are strictly `native` and varargs (`Object...`).
- **Estimated gain:** **0.4–0.7% total CPU**.

### 22. `unboxed` calls `q.java_lang_j` 8 times on every reference-typed expression
- **File & line:** `inc/gen/box.blood:9-13`, called at `inc/gen/expr.blood:55, 62, 121, 139, 495, 975` and `inc/gen/switch.blood:234`
- **Profile counter (`df.sample`):** `Q.java_lang` = **20 self**; `Gen.expr` = **1,554 inclusive**; `Gen.compare` = **177 inclusive**.
- **What happens:** For every reference type `t > JT_NULL` (including `String`, `Object`, and every user/protobuf class), `unboxed(q, t)` loops over all 8 `BOXES` entries, calling `q.java_lang_j(b.1)` 8 times (8 `hash_str` + cache lookups!). `Gen.expr` even calls `unboxed(mut q, want)` at line 121 **before** checking `if is_ref(want) && !is_ref(own)` — so even for `String` constants or primitive targets it runs all 8 lookups.
- **How often:** Every constant expression, assignment, comparison, coercion, and string concat operand.
- **How to change it:** Cache the 8 wrapper `JTy` IDs (`[u32; 8]`) on `Gen` (or `JPool`) once per file/world, and check `q.jt.nodes[t].file == lang_file` (or compare against the 8 cached `u32`s in a flat array) with zero `hash_str` calls. Also move `unboxed(mut q, want)` inside `if is_ref(want) && !is_ref(own)` in `Gen.expr:121`.
- **Correctness risk:** Negligible.
- **Estimated gain:** **0.4–0.6% total CPU**.

### 23. `Q.jattr_name` -> `Q.jattr_ty` repeats `ja_decls` and `find_local` binary search (`partition_point`) for already-resolved locals
- **File & line:** `incls/engine/sem/java_attr.blood:152-158, 655-657`
- **Profile counter (`df.sample`):** `ls.find_local` = **109 self samples in `std.slice.partition_point`** (#1 caller of `partition_point` in the entire profile!); `Q.jattr_name` = **488 inclusive** (3.49%, 46 self).
- **What happens:** When `jattr_name` resolves a local variable (`h.def == DEF_LOCAL`, line 655), it already has `h.local`, yet calls `q.jattr_ty(cx, mut a, id)` (line 656). `jattr_ty` then calls `ja_decls(cx, mut a)` and calls `find_local(cx, h, at)` (`partition_point` over `cx.order`) to find the exact same local `h.local` again!
- **How often:** Every local variable read in codegen (`Gen.load` -> `jattr_name` -> `jattr_ty`).
- **How to change it:** In `jattr_name:656`, call `q.jattr_local(cx, mut a, h.local)` directly (or pass `h.local` into a helper) instead of re-entering `jattr_ty` and binary-searching `cx.order`.
- **Correctness risk:** Low — verify that `jattr_local` handles `var` locals via `a.inf.decls` identically to `jattr_ty:157`.
- **Estimated gain:** **0.4–0.6% total CPU**.

### 24. Double-cloning every `.class` byte buffer in `generate` & `Target.compile`, and rebuilding `Q` per file in `typed_run`
- **File & line:** `inc/cli/typed.blood:417-418, 511-516, 553`
- **Profile counter (`df.sample`):** `cli.typed_run` = **40 self samples in `__blood_drop_t_Str`** (29 at L512, 11 at L515) + **10 self in `__blood_dispose_t_Buf_Ty`**.
- **What happens:** (1) `generate` (`typed.blood:553`) clones every generated class buffer (`c.name.clone(), c.bytes.clone()`) out of `g.out` instead of `move`ing `g.out`. (2) `Target.compile` (`typed.blood:417-418`) clones every `c.1` (`Vec<u8>`) a second time into `all`. (3) `typed_run` (`typed.blood:511-516`) allocates a brand new `Q.new(w)` and calls `q.inherit(mut old)` and drops `old` on every file in a run, tearing down and recreating `Q`'s maps/buffers per file.
- **How often:** Every emitted `.class` file (hundreds/thousands per module) and every `.java` file.
- **How to change it:** (1) Use `for c in move g.out { out.classes.push((c.name, c.bytes)) }` in `generate`. (2) Add `q.reset_for_next_file()` on `Q` to clear only per-file state in place instead of `Q.new(w)` + `q.inherit(mut old)` + dropping `old`.
- **Correctness risk:** Low — `q.inherit` already defines exactly which fields survive across files in a run.
- **Estimated gain:** **0.4–0.6% total CPU**.

### 25. `ConstPool.clear` zeroes the entire unshrunk `cp.table` per class, and `ConstPool.sym` runs `is_plain` on known-ASCII names/descriptors
- **File & line:** `inc/classfile/cp.blood:195-210` (`clear`), `402-408` (`sym`), `inc/classfile/blob.blood:102` (`begin_attr`)
- **Profile counter (`df.sample`):** `ConstPool.sym_mutf8` = **137 inclusive** (0.98%); `ConstPool.find_text` = **93 inclusive, 85 self**; `ConstPool.node` = **48 self**.
- **What happens:** `cp.table` starts at 1,024 entries (8 KB) and doubles without bound for large outer classes (e.g., 8,192–16,384 entries = 64–128 KB). `ConstPool.clear()` zeroes every element of `cp.table` in a scalar `for i in 0..cp.table.len()` loop for every subsequent tiny inner class in the file (a protobuf file has 50–100 inner classes!). Also, `Blob.begin_attr`, `ClassWriter.begin`, `Gen.member`, etc. call `cp.sym(...)` which scans every byte in `is_plain` even for constant ASCII attribute names (`"Code"`, `"LineNumberTable"`, `"Signature"`, descriptors).
- **How often:** `clear`: once per class; `sym`: dozens to hundreds of times per class.
- **How to change it:** (1) Track occupied slots or shrink `cp.table` back to 1,024 if `cp.nodes.len() < 256 && cp.table.len() > 2048` (or use a generation counter / `memset` via `fill`). (2) Call `cp.sym_mutf8` directly for known-ASCII literals (attribute names, `"<init>"`, `"()V"`, JVM descriptors) and cache the `u32` IDs of `"Code"`, `"LineNumberTable"`, `"StackMapTable"`, `"Signature"`, `"Deprecated"` in `ConstPool.seed()`.
- **Correctness risk:** Negligible — ASCII is always valid modified UTF-8.
- **Estimated gain:** **0.4–0.6% total CPU**.

### 26. `is_marked`, `marks`, `annos_of`, `field_types`, `method_types`, and `on_modified` re-call `mods_end` up to 7× on the same declaration
- **File & line:** `inc/gen/anno.blood:113` (`is_marked`), `123-128` (`annos_of`), `708-709` (`on_modified`), `740-750` (`field_types`), `806-835` (`method_types`)
- **Profile counter (`df.sample`):** `gen.mods_end` = **247 inclusive** (1.77%), **85 self**; `gen.is_marked` = **66 inclusive**.
- **What happens:** `is_marked(cx, i)` (`anno.blood:113`) literally calls `mods_end(cx, i)` **twice** in one expression (`has_anno(cx, i, mods_end(cx, i)) || is_anno(cx, past_params(cx, mods_end(cx, i)))`). Then `annos_of` calls `mods_end(cx, ta)` a 3rd time, `field_types` calls it a 4th time, and `on_modified` calls `is_marked` (5th, 6th) and `annos_of` (7th) — on the exact same `n.a` token! Similarly, `method_types` calls `mods_end(cx, pn.a)` twice per parameter (lines 828 and 833).
- **How often:** Every field, method, parameter, and class declaration.
- **How to change it:** Bind `let e = mods_end(cx, i)` once in `is_marked`, pass `e` into `annos_of`/`on_modified`, and compute `mods_end(cx, n.a)` once per declaration and pass it to `marks` and `field_types`/`method_types`.
- **Correctness risk:** Zero.
- **Estimated gain:** **0.4–0.6% total CPU** (even after fixing `hash_str` in #3).

### 27. `Gen.find_trails` iterates `kids(a, n)` 3× per class and runs `written_mods` 2× per `J_FIELDS` node
- **File & line:** `inc/gen/gen.blood:328-350`
- **Profile counter (`df.sample`):** `Gen.find_trails` = **508 inclusive** (3.64%).
- **What happens:** Line 330 allocates `ks = kids(a, n)` to recurse on children, then line 336 loops `for statics in [false, true]` and calls `kids(a, n)` **twice more** (allocating two more `Vec<u32>`s), and inside that loop calls `kids(a, c)` and `written_mods` on every `J_FIELDS` node **twice** (once for `statics = false`, once for `statics = true`).
- **How often:** Every class in every file.
- **How to change it:** In a single pass over `0..n.n`, track `(last_inst_line, last_stat_line)` simultaneously: compute `written_mods` once per `J_FIELDS` node, update the appropriate line, and then apply `last_inst_line` followed by `last_stat_line` to `t`! Zero extra `kids` allocations, half the `written_mods` calls.
- **Correctness risk:** Zero — `t` only keeps the last matching line, so `last_stat_line` (if non-zero) wins over `last_inst_line` (if non-zero), which wins over the incoming/assert `t`.
- **Estimated gain:** **0.3–0.5% total CPU**.

### 28. Fusing 5 full-file passes and 3 per-class passes in `Gen.file` and `Gen.class`
- **File & line:** `inc/gen/gen.blood:288-298`, `inc/gen/class.blood:156-161`
- **What happens:** Before emitting bytecode, `Gen.file` makes 5 separate full-file traversals: `g.survey` (nodes + syms + DFS), `g.no_newer` (2 token scans + all nodes), `for n in a.c.tree.nodes` for `has_pats` (note: **missing `break`** once `g.has_pats = true`!), `g.find_maps` (all nodes), and `g.find_trails` (all nodes). Then `Gen.class` makes 3 more per-class AST walks (`find_lambdas`, `homes`, `asserts`).
- **How often:** Every compiled `.java` file and class.
- **How to change it:** During `Gen.survey`'s linear scan of `a.c.tree.nodes`, set summary bits (`has_pats`, `has_asserts`, `has_switch`, `has_lambdas`, `has_mrefs`) in one pass (and add `break` if kept separate). Gate `find_maps`, `asserts`, and `find_lambdas` on those bits.
- **Correctness risk:** Zero.
- **Estimated gain:** **0.4–0.6% total CPU** (synergistic with #13, #14, #15, #16).

### 29. `sig_method` and `placed` recursively clone every `Ty` and query `java_throws` even for non-generic methods
- **File & line:** `inc/gen/sig.blood:37-45` (`placed`), `192-206` (`sig_method`)
- **Profile counter (`df.sample`):** `gen.sig_method` = **7 self in `__blood_retain_t_Buf_Ty`**, **2 in `__blood_dispose_t_Buf_Ty`**; `Q.java_throws` = **20 self**.
- **What happens:** `sig_method` calls `placed` on every parameter and return type and calls `q.java_throws(r)` before checking if the method needs a generic `Signature` attribute at all. Inside `placed(q, cx, site, t)`, line 38 executes `let o = t.clone(); o.args = []` unconditionally — even when `t` is a primitive (`int`, `boolean`, `void`) or non-generic top-level class (`t.args.len() == 0 && !is_inner`), cloning `t` and allocating `ps: Vec<Ty>` only to discard everything when `!need`!
- **How often:** Every method and constructor in every class.
- **How to change it:** (1) In `placed`, add a fast path before cloning: `if t.k == TY_BUILTIN && t.args.len() == 0 { return .Some(t) }` and `if t.k == TY_INST && t.args.len() == 0 && !is_inner(q, t.r) { return .Some(t) }`. (2) In `sig_method`, check whether `always || tparams.len > 0 || is_generic(ret)` or any param `is_generic` or `is_inner` before allocating `ps` and calling `placed`. (Note: `java_throws` already fast-paths `raw[len - 1] == ')'`, so checking it only when `y.params` doesn't end in `')'` avoids even the map lookup.)
- **Correctness risk:** Low — non-inner non-generic types cannot become generic via `placed`.
- **Estimated gain:** **0.3–0.5% total CPU**.

### 30. Linear scan `for x in rows` in `Gen.add_row` (and `lookup_listed`) for every class reference in `Gen.nesting`
- **File & line:** `inc/gen/class.blood:388-394` (`Gen.add_row`), `inc/gen/anno.blood:957-960` (`Gen.lookup_listed`)
- **Profile counter (`df.sample`):** `Gen.nesting` = **337 inclusive** (2.41%).
- **What happens:** `Gen.add_row` checks membership in `rows: Vec<Ref>` with a linear loop `for x in rows { if x.file == r.file && x.sym == r.sym { return } }` on every constant pool class/descriptor/signature reference, every member, and every attribute. For protobuf outer classes that reference 50–100+ nested message/builder classes, this is $O(R \cdot N)$ where $N$ is total class references in the class file.
- **How often:** Every nested class reference in `row_pool`, `row_members`, `row_attrs`, and `classes_of`.
- **How to change it:** Maintain a `seen_rows: Set<u64>` (keyed by `(r.file << 32) | r.sym`, cleared per class on `Gen`) alongside `rows: Vec<Ref>` so duplicate checks are $O(1)$ while preserving exact insertion order.
- **Correctness risk:** Zero.
- **Estimated gain:** **0.2–0.4% total CPU**.

### 31. `Gen.imported` rescans all file tokens from `0` to `{` twice on every static-imported member access
- **File & line:** `inc/gen/expr.blood:529-549`
- **What happens:** Whenever code accesses an unqualified static member not declared in an enclosing class (i.e., via `import static`), `Gen.imported` loops `for star in [false, true]` and scans every token from `0` until `{`, calling `langserve.hash_str("import")` and `langserve.hash_str("static")` on every token, constructing `path` via `from_utf8_lossy`, and calling `q.java_class` on every matching import.
- **How often:** Every unqualified static-imported field/method access in the file.
- **How to change it:** Parse the file's `import static` declarations **once** in `Gen.survey` into two small vectors on `Gen`: `static_exact: Vec<(u32, Ref)>` and `static_star: Vec<Ref>` (resolving `q.java_class` lazily or once per import).
- **Correctness risk:** Negligible.
- **Estimated gain:** **0.2–0.5% total CPU** on files using static imports (e.g. test files, Assert/Collections/Protobuf helpers).

### 32. `Q.java_cands_j` clones `q.line(id).kin[k - 1].args[ki]` just to pass it read-only to `q.jty_from`
- **File & line:** `incls/engine/sem/java_over.blood:1474-1484`
- **Profile counter (`df.sample`):** `Q.java_cands_j` = **142 inclusive** (1.02%), **29 self**.
- **What happens:** Inside the inner loop over matching method candidates for a supertype `k - 1` with generic arguments (`kin_f[k - 1] & 2 != 0`), `java_cands_j` executes `let x = q.line(id).kin[k - 1].args[ki].clone(); few[ki] = q.jt.subst(q.jty_from(x), t.r, t_list)` — deep-cloning the `Ty` (and its nested `args: Vec<Ty>`) solely to intern it into a `JTy` ID and drop `x`! Furthermore, `args_list` depends only on `(t, id, k)`, not on the individual method `s`, yet it is recomputed for every overload `s` of the same name in `r`.
- **How often:** Once per candidate overload on a generic supertype during overload resolution.
- **How to change it:** (1) Cache the `JPool` list ID of `kin[k - 1].args` on `Line` (or convert `kin[k - 1].args` to `JTy` IDs once without cloning `Ty`). (2) Hoist `args_list` computation out of the `for s in a..b` loop (compute lazily on the first matching method `s` in supertype `k`).
- **Correctness risk:** Zero.
- **Estimated gain:** **0.2–0.4% total CPU**.

### 33. `Gen.number` walks the entire class AST allocating `kids` when `g.hop_at` is sparse, and `inside_out` clones `g.drops` per class
- **File & line:** `inc/gen/reach.blood:88-107, 194`
- **Profile counter (`df.sample`):** `Gen.number` = **77 total stack samples**.
- **What happens:** (1) In `inside_out`, whenever any class has an access method (`any`), `Gen.number` walks every single AST node of that class, calling `kids(a, n)` at every node and `g.hop_at.lookup(id)` at every node, even if only 1–2 nodes in the entire class are in `g.hop_at`. (2) Line 194 executes `let drops = g.drops.clone()` for every class in `inside_out`, even when `g.drops` is empty or the class is not a non-static inner class that can be retried (`major >= 62 && g.inner(q, r)`).
- **How often:** Once per class with hops (`number`); once per class in `inside_out` (`drops.clone()`).
- **How to change it:** (1) In `number`, index `a.c.tree.kid(n, i)` directly without `kids(a, n)`, and check `g.hop_at.len() > 0` or pre-mark ancestor nodes of `hop_at` keys (just like `ja_name` does in `java_attr.blood:1649`!) so subtrees with no hops are skipped in O(1). (2) Only clone `g.drops` when `!g.drops.is_empty() && major >= 62u16 && g.inner(q, r)`.
- **Correctness risk:** Negligible.
- **Estimated gain:** **0.2–0.4% total CPU**.

### 34. `doc_tag` allocates `std.bytes.of_str("@deprecated")` on every Javadoc comment
- **File & line:** `inc/gen/anno.blood:495-541` (`doc_deprecated`, `doc_tag`)
- **Profile counter (`df.sample`):** `gen.doc_deprecated` = **56 inclusive** (0.40%), **27 self**.
- **What happens:** `Gen.marks` calls `doc_deprecated` on every class, field, method, and enum constant. Every Javadoc comment (`/** ... */`, which generated protobufs put on almost every method and class!) enters `doc_tag`, which allocates a `Vec<u8>` via `let tag = std.bytes.of_str("@deprecated")` on every call, and compares byte-by-byte at the start of every Javadoc line.
- **How often:** Every Javadoc comment in every file (hundreds per protobuf file).
- **How to change it:** Use a byte-slice literal `b"@deprecated"` (zero allocation) and check `std.bytes.eq(s[i..i + 11], b"@deprecated")`. Also in `doc_deprecated`, scan for `/**` or skip immediately if `end - i < 15` (a comment shorter than `/**@deprecated*/` cannot contain the tag).
- **Correctness risk:** Low — keep the `\u` escape check inside `doc_tag` if `end - i >= 10` (since `\u0040` could still trigger `.None` on shorter comments, so only skip `doc_tag` when `end - i < 6`).
- **Estimated gain:** **0.2–0.3% total CPU**.

### 35. `Gen.settled` looks up `q.w.class_facts` on every `cname`, `note_member`, and `note_type`, even for source files
- **File & line:** `inc/gen/level.blood:5-9`, called at `inc/gen/gen.blood:237, 246, 253`
- **Profile counter (`df.sample`):** `Gen.settled` = **66 inclusive** (0.47%), **24 self**, plus **42 self samples in `std.seek`** (#4 top caller of `std.seek` in the entire profile!).
- **What happens:** Every `Gen.cname`, `Gen.note_member`, and `Gen.note_type` calls `g.settled(q, r)`, which hashes `r.file` and probes `q.w.class_facts.get_view(r.file)` — even when `r.file` is a source file (`!q.w.x.files[r.file].external`, which is NEVER in `class_facts`!) or a non-JDK jar class (only JDK classes have `JF_PREVIEW`), or a class already checked in this file.
- **How often:** Every type, field, and method reference in codegen.
- **How to change it:** Guard `Gen.settled` with `if !q.w.x.files[r.file.to_u64()].external { return }` (a single array index + bool check!) — or even better, check if the file is in the JDK (preview features only exist in JDK classes) and cache checked `r.file`s that have zero preview symbols as a bitset/flag on `ClassFacts`.
- **Correctness risk:** Zero — source files are never in `class_facts`.
- **Estimated gain:** **0.3–0.5% total CPU**.

### 36. `Gen.call` computes `erased(mut q, c.site)` 3× per call and `Gen.load` calls `jattr_field_const` twice
- **File & line:** `inc/gen/expr.blood:605-611` (`Gen.load`), `inc/gen/expr.blood:747-760` (`Gen.call`)
- **Profile counter (`df.sample`):** `Gen.call` = **1,888 inclusive**; `Gen.load` = **560 inclusive**; `Gen.receiver` = **350 inclusive**; `Gen.owner` = **325 inclusive**.
- **What happens:** In `Gen.call`, `erased(mut q, c.site)` is computed inside `g.receiver` (`expr.blood:662`), again inside `g.owner` (`expr.blood:555`), and a **third** time at `expr.blood:758` (`let st = erased(mut q, c.site)`). Similarly, in `Gen.load`, `q.jattr_field_const(r.r)` is called at line 605 (`!(q.jattr_field_const(r.r) is .None)`), again at line 608 (`g.push(q.jattr_field_const(r.r), t)`), and if not taken, again inside `g.known_field` (`expr.blood:577`)!
- **How often:** Every method call (`call`) and every field load (`load`).
- **How to change it:** Compute `let st = erased(mut q, c.site)` once in `Gen.call` (updating only if `c.site` changes from `seen_as`/`imported`) and pass `st` to `receiver`/`owner`. In `Gen.load`, bind `let fc = q.jattr_field_const(r.r)` once (only when `n.k == J_FIELD`) and reuse `fc`.
- **Correctness risk:** Zero.
- **Estimated gain:** **0.2–0.4% total CPU**.

### 37. `JarBuilder.add_entry` clones every class byte buffer and path, and `JarBuilder.finish` copies path bytes twice
- **File & line:** `inc/classfile/jar.blood:36-38, 65-95`, called from `inc/cli/typed.blood:574-581` (`jar_of`)
- **What happens:** `JarBuilder.add_entry` clones `data: Vec<u8>` and `path: str`, even though `jar_of` (and callers) only pass owned/temporary buffers to build a jar and discard `JarBuilder` in `finish`. Inside `finish`, `entry.path` is converted to `Vec<u8>` via `std.bytes.of_str(entry.path)` (allocating a new `Vec<u8>` per class) and copied into `out` twice.
- **How often:** Once per class file whenever a `.jar` / `.ijar` is written.
- **How to change it:** Accept `move data: Vec<u8>` in `add_entry` (or add `add_entry_owned`), and write `entry.path` directly as a `[u8]` slice (`out.push_bytes(entry.path)`) without allocating `CentralDirRecord.path_bytes: Vec<u8>` (keep the entry index or `path: str` directly).
- **Correctness risk:** Zero.
- **Estimated gain:** **0.1–0.3% total CPU** (significant when `--output-jar` / `-ijar` or partial-compile fallback is used).

### 38. Vectors growing without `with_capacity` in hot paths (`Blob`, `Gen.bridges`, `Gen.inner_rows`, `Gen.survey`, `Target.compile`)
- **File & line:** `inc/classfile/blob.blood:18` (`Blob.new`), `inc/gen/class.blood:365` (`inner_rows`), `inc/gen/class.blood:585-607` (`bridges`), `inc/gen/local.blood:41-47` (`survey`), `inc/cli/typed.blood:392-393` (`Target.compile`)
- **Profile counter (`df.sample`):** `std.rt.buf_resize_realloc` = **83 stack samples**; `std.rt.buf_grow_val_slow` = **77 stack samples**; `_realloc` = **74 stack samples**; `_malloc_zone_realloc` = **68 stack samples**; `_platform_memmove` from `xzm_malloc_zone_malloc_type_realloc` = **83 self samples** (#1 caller of `_platform_memmove`!).
- **What happens:** Several hot vectors start empty (`[]`, capacity 0) and reallocate repeatedly:
  - `Blob.new()` (`blob.blood:18`) initializes `bytes: [], refs: [], open: []` even for `ClassWriter.fields`, `ClassWriter.methods`, and `ClassWriter.attrs`, causing repeated doublings on the first class of every file.
  - `Gen.inner_rows` (`class.blood:365`) creates `let out: Vec<InnerClassRow> = []` when `rows.len() + 1` is known upfront.
  - `Gen.bridges` (`class.blood:585-586`) creates `had: []`, `own: []` when `ks.len()` gives a tight upper bound.
  - `Target.compile` (`typed.blood:392-393`) creates `again: []`, `wants: []`, and `runs_of` (`typed.blood:483`) creates `out: []`.
- **How often:** Every class (`Blob`, `inner_rows`, `bridges`) and every compilation round (`Target.compile`).
- **How to change it:** Pre-size `ClassWriter`'s `fields`/`methods`/`attrs` `Blob`s (e.g., `bytes: Vec.with_capacity(1024)`, `refs: Vec.with_capacity(128)`, `open: Vec.with_capacity(8)`), `inner_rows`'s `out` to `rows.len() + 1`, and `bridges`'s `own`/`had` to `ks.len()`.
- **Correctness risk:** Zero.
- **Estimated gain:** **0.2–0.4% total CPU**.

### 39. `Gen.run_last` deep-clones `Exit` structs (including `gaps` and `kept` vectors) in and out of `inner`
- **File & line:** `inc/gen/flow.blood:5-19`
- **What happens:** Whenever a `return`, `break`, `continue`, or `yield` exits through a `finally`, `synchronized`, or `try-with-resources` block, `run_last` pops `Exit` entries by cloning them into `inner` (`g.exits[len - 1].clone()`, which clones `gaps: Vec<u32>` and `kept: Vec<u32>`), clones `e` again (`inner[len - 1].clone()`), and then clones every `Exit` back into `g.exits`!
- **How often:** Every early exit (`return`/`break`/`continue`/`yield`) inside `try`/`finally`/`synchronized`/try-with-resources.
- **How to change it:** Use `g.exits.pop()` (moving each `Exit` without cloning!) into `inner`, read `e` by view or move back with `inner.pop()`, so zero `Vec<u32>` allocations occur.
- **Correctness risk:** Zero.
- **Estimated gain:** **0.1–0.2% total CPU**.

### 40. `classfile/reader.blood`: `cp_utf8` clones `str` on every skipped attribute name (`Code`, `LineNumberTable`, etc.) and `parse_annotations_attr` clones every `AnnotationInfo`
- **File & line:** `inc/classfile/reader.blood:195-203` (`cp_utf8`), `458-480` (fields), `509-541` (methods), `567-592` (class attributes)
- **What happens:** During `read_class` (used when loading jar/jmod/ct.sym classes in `ClasspathIndex`), every attribute of every field, method, and class calls `let attr_name = cp_utf8(cp, attr_name_cp) ?? ""`, which **clones the UTF-8 `str`** from `cp` — even for `"Code"`, `"LineNumberTable"`, `"StackMapTable"`, `"LocalVariableTable"`, and `"MethodParameters"`, which `read_class` immediately skips! And for `"RuntimeVisibleAnnotations"`, `for a in parsed { m_anns.push(a.clone()) }` clones every `AnnotationInfo` (including `element_names: Vec<str>`) instead of moving `parsed`.
- **How often:** Every attribute of every field and method of every `.class` file parsed by `read_class`.
- **How to change it:** Pre-scan `cp` once (or match `cp[attr_name_cp]` directly without cloning `s`) to record the `u16` CP indices of `"Signature"`, `"ConstantValue"`, `"Exceptions"`, `"SourceFile"`, and `"RuntimeVisibleAnnotations"`, then compare `attr_name_cp == idx_signature` (a single `u16` comparison, zero string clones!). Move `parsed` elements via `for a in move parsed`.
- **Correctness risk:** Zero.
- **Estimated gain:** **0.1–0.2% total CPU** (higher on cold builds with heavy `ClasspathIndex` jar loading).

---

## Summary of Estimated Combined Gain

| Group | Findings | Estimated CPU Gain |
|---|---|---|
| Top 10 (profile-verified hotspots) | #1 – #10 | **~22–34% total CPU** |
| Remaining 30 findings | #11 – #40 | **~8–14% total CPU** |
| **Total (allowing for overlap)** | **#1 – #40** | **~28–42% total CPU** |

*(Note: In `df.sample`, `__ulock_wait2` accounts for 17.21% of wall/thread samples and file I/O `open`/`close`/`write` accounts for ~6% — the percentages above are relative to total active samples, so a ~30% reduction in active CPU instructions translates to an even larger speedup on pure compute time, bringing redeye significantly further ahead of warm javac.)*
