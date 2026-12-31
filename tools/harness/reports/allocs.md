# Allocation Profile & Optimization Report (`allocs`)

> **Status**: Early ranking published for other agents (Dialogflow full 40-site breakdown complete; `commons-lang` and `jackson-databind` per-site breakdowns refreshing after filtering out child `javac` overwrite). Patches & microbenchmarks in progress.

## 1. Allocator & Measurement Method

Blood's runtime (`std.rt.slab` / `std.rt.buf`) uses a thread-local size-class slab allocator (2 MiB `mmap` slabs) backed by `malloc`/`calloc`/`realloc`/`posix_memalign`/`free` for large allocations.
Setting **`BLOOD_RT_NOCACHE=1`** bypasses the slab cache so **every single Blood heap allocation** (`Vec`, `Str`, `Bytes`, `Map`, boxed values, `Buf<Ty>` retains/clones) routes directly through `malloc`/`calloc`/`realloc`/`posix_memalign`/`free`.

We built a lightweight `DYLD_INSERT_LIBRARIES` interposer ([alloc_prof.c](file://$REDEYE_WORK/neon/allocs/alloc_prof.c)) that:
- Counts **100% of allocations, frees, total bytes, and exact power-of-2 size histogram** atomically.
- Samples **1 in 512** allocations with a **10-frame arm64 frame-pointer backtrace** (0 dropped sites, `SITE_CAP=65536`) and tracks **lifetime** (how many allocations elapsed before `free(ptr)`).
- Batch-symbolizes all PCs via `atos` against our copied `redeye` + `redeye.dSYM` (`$SP/inc/build/redeye` snapshot).

---

## 2. Summary Across All Three Workloads

| Metric | Dialogflow (`proto-dialogflow-v2`) | `commons-lang` | `jackson-databind` |
|---|---:|---:|---:|
| Source files / bytes | 732 / 24.49 MB | 246 / 4.44 MB | 513 / 4.59 MB |
| Output classes | 2,320 | 414 | 801 |
| **Total allocations** | **23,997,994** | **2,091,683** | **4,134,153** |
| **Total bytes allocated** | **6.58 GiB** (7,061 MB) | **787.6 MiB** (826 MB) | **1.23 GiB** (1,320 MB) |
| Avg bytes / alloc | 294.2 B | 394.8 B | 319.2 B |
| **Allocs / source byte** | **0.980** | **0.471** | **0.900** |
| **Bytes / source byte** | **288.3 B** | **185.9 B** | **287.3 B** |
| **Allocs / class** | **10,344** | **5,052** | **5,161** |
| **Bytes / class** | **2,972 KiB** | **1,948 KiB** | **1,609 KiB** |
| **Freed within <= 2 allocs** | **27.3%** | **18.6%** | **21.6%** |
| **Freed within <= 16 allocs** | **80.2%** | **58.4%** | **64.4%** |
| **Freed within <= 256 allocs** | **91.3%** | **78.4%** | **79.4%** |
| Tiny allocs (32..127 B) | **80.4%** (19.29M) | **75.7%** (1.58M) | **77.9%** (3.22M) |

**Key takeaway**: Over **80% of all allocations on Dialogflow are 32–127 bytes and freed within 16 allocations** — pure short-lived churn (copied AST child lists, temporary strings, deep-cloned `Buf<Ty>` / `Map.lookup` results).

---

## 3. Dialogflow Size & Lifetime Distribution

### Size Distribution (exact, 23,997,994 allocs)
| Size Bucket | Count | Share |
|---|---:|---:|
| 32..63 B | 6,246,674 | 26.03% |
| 64..127 B | 13,048,205 | 54.37% |
| 128..255 B | 2,139,811 | 8.92% |
| 256..511 B | 1,676,664 | 6.99% |
| 512..1023 B | 415,149 | 1.73% |
| 1..4 KiB | 297,444 | 1.24% |
| 4..64 KiB | 162,893 | 0.68% |
| >= 64 KiB | 11,133 | 0.05% |

### Lifetime Distribution (sampled 1/512, 46,872 samples, 99.998% freed before exit)
- `<= 2` allocs (immediate): **27.26%**
- `3..16` allocs: **52.99%** (cumulative **80.25%**)
- `17..256` allocs: **11.04%** (cumulative **91.29%**)
- `257..4096` allocs: **2.45%**
- `> 4096` allocs: **6.27%**

---

## 4. Top 40 Allocation Sites on Dialogflow (by Count)

*Estimated counts = `sampled * 512`. `imm%` = fraction freed within `<= 16` allocations.*

| # | Function (`file:line`) | Est. Count | Share | Est. Bytes | Avg B | Imm% | Reason in Code |
|---:|---|---:|---:|---:|---:|---:|---|
| 1 | `gen.kids` (`gen/gen.blood:188`, via `reach.blood:93`, `stmt.blood`, `expr.blood`, ...) | **4,096,512** | **17.07%** | 127.7 MiB | 33 | 82% | Allocates a fresh `Vec<u32>` copying `a.c.tree.kid(n, i)` for every AST node visited in `gen/` |
| 2 | `ls.Q.java_type_at` (`sem/java.blood:5118`) | **1,769,472** | **7.37%** | 109.1 MiB | 65 | 98% | Builds `dotted` string segment-by-segment (`from_utf8_lossy` + `push(".")` + `push(...)`) solely to hash into `(ph, h)` in `java_class` |
| 3 | `ls.Q.java_params_of` (`sem/java.blood:2109`) | **1,090,560** | **4.54%** | 100.3 MiB | 96 | 83% | `q.psigs.lookup(r)` deep-clones `Vec<Ty>` (`__blood_retain_t_Buf_Ty`) on every cache hit |
| 4 | `gen.class_name` (`gen/gen.blood:225`) | **983,040** | **4.10%** | 68.7 MiB | 73 | 99% | Calls `desc(q, t)` (`"Lfoo/Bar;"`), then clones `d[1..len-1]` to strip the `"L"` and `";"` just added |
| 5 | `ls.Q.jattr_binary` (`sem/java_attr.blood:1615`) | **864,768** | **3.60%** | 61.4 MiB | 74 | 98% | `q.jt.bins.lookup(r)` clones cached binary name `str` on every hit (mostly from `ja_desc` <- `class_name`) |
| 6 | `ls.Q.ja_desc` (`sem/java_attr.blood:1588`) | **700,416** | **2.92%** | 51.9 MiB | 78 | 92% | Builds `"L" + n + ";"` via `str.push` (grows twice) mostly for `gen.class_name` which immediately strips `L`/`;` |
| 7 | `gen.Gen.no_newer` (`gen/level.blood:27`) | **617,984** | **2.58%** | 19.1 MiB | 32 | 100% | Calls `let ks = kids(a, n)` unconditionally on every AST node in the file even when `ks` is unused |
| 8 | `ls.java_written` (`sem/java.blood:436`) | **583,168** | **2.43%** | 36.0 MiB | 65 | 99% | Concatenates token slices via `from_utf8_lossy` + `out.push(...)` without reserve (used by `java_ref_in` / `primary`) |
| 9 | `std.Show_for_str` via `ls.Q.java_ref_in` (`sem/java.blood:4737`) | **576,512** | **2.40%** | 36.0 MiB | 65 | 100% | String interpolation `"${java_written(...)}.${from_utf8_lossy(...)}"` passed to `java_class` which only hashes it |
| 10 | `ls.Q.jc_decl` (`sem/java_decl.blood:659`) | **355,840** | **1.48%** | 24.4 MiB | 72 | 99% | Clones `self_args` / `kin[..].args` (`Vec<Ty>`) inside concrete-method loop before checking arity (`pmin`/`pmax`) |
| 11 | `ls.Q.jc_decl` (`sem/java_decl.blood:1107`) | **306,176** | **1.28%** | 21.0 MiB | 72 | 98% | Clones `kin[c_ki].args` (`Vec<Ty>`) inside interface-implementation check loop before checking arity |
| 12 | `ls.Q.java_args` (`sem/java.blood:4942`) | **257,536** | **1.07%** | 64.8 MiB | 264 | 85% | `Vec<Ty>` grows on `push` while parsing type arguments `<A, B, ...>` |
| 13 | `ls.Q.java_sig` (`sem/java.blood:2049`) | **250,368** | **1.04%** | 28.7 MiB | 120 | 84% | `Map.lookup` clones `Ty` (and its `args: Vec<Ty>`) on every signature cache hit |
| 14 | `gen.Gen.bridged` (`gen/class.blood:704`) | **249,856** | **1.04%** | 24.4 MiB | 102 | 100% | `t.desc(h.1)` allocates a `str` per hidden method just to compare `== d` |
| 15 | `ls.Q.java_merge_j` (`sem/java_over.blood:1528`) | **243,712** | **1.02%** | 17.2 MiB | 74 | 56% | `out.push(c)` grows `s.cs: Vec<JCandJ>` from capacity 0 |
| 16 | `gen.Gen.cname` (`gen/gen.blood:239`) | **241,664** | **1.01%** | 19.3 MiB | 84 | 98% | Unconditionally clones `s` (`s.clone()`) *before* checking `if !g.mentioned.contains(c)` |
| 17 | `ls.Q.java_set` (`sem/java_over.blood:2190`) | **238,592** | **0.99%** | 7.3 MiB | 32 | 62% | `s.off.push(...)` grows from capacity 0 even though `s.cs.len()` is known |
| 18 | `ls.Q.java_set` (`sem/java_over.blood:2192`) | **230,912** | **0.96%** | 7.1 MiB | 32 | 64% | `s.len.push(...)` grows a second parallel `Vec<u32>` from capacity 0 |
| 19 | `ls.Q.java_line` (`sem/java.blood:791`) | **229,888** | **0.96%** | 15.5 MiB | 71 | 50% | `Map.put_slow` / `map_init_first` allocating small per-class maps |
| 20 | `ls.ClassFacts.hidden_of` (`idx/class_facts.blood:140`) | **196,608** | **0.82%** | **257.9 MiB** | 1376 | 88% | Allocates `Vec<(str, ClassFact)>` + a `str` per hidden method solely for `Gen.bridged` existence check |
| 21 | `ls.Q.ex_find` (`sem/java_throw.blood:37`) | **184,832** | **0.77%** | 18.6 MiB | 105 | 98% | `c.hits.lookup(id)` clones `JHit` (including `args: Vec<Ty>`) |
| 22 | `ls.Q.jattr_method_desc` (`sem/java_attr.blood:1598`) | **173,056** | **0.72%** | 14.7 MiB | 89 | 82% | `t.desc(f)` allocates a new `str` from `ClassFacts` bytes on every call |
| 23 | `ls.java_split` (`syn/java.blood:561`) | **173,056** | **0.72%** | 10.6 MiB | 64 | 100% | Allocates `Vec<(u32, u32)>` splitting parameter lists |
| 24 | `ls.Q.jty_to` (`sem/java_ty.blood:872`) | **171,008** | **0.71%** | 21.6 MiB | 132 | 72% | Reconstructs heap-allocated `Ty` tree from interned `JPool` id (often just to call `ja_desc`) |
| 25 | `ls.Q.java_ref` (`sem/java.blood:4586`) | **164,864** | **0.69%** | **494.7 MiB** | 3146 | 0% | `q.jt.jref_vals.push((h.clone(), ...))` clones `Hit` + grows `jref_vals` without reserve |
| 26 | `ls.Q.java_params_of` (`sem/java.blood:2100+`) | **162,816** | **0.68%** | 41.0 MiB | 264 | 89% | Building `out: Vec<Ty>` on `psigs` cache miss |
| 27 | `ls.Q.java_as` (`sem/java.blood:918`) | **160,768** | **0.67%** | 40.5 MiB | 264 | 98% | Allocates `Vec<Ty>` for supertype argument projection |
| 28 | `ls.Q.java_argv` (`sem/java_over.blood:53`) | **156,672** | **0.65%** | 58.6 MiB | 392 | 56% | `Vec.with_capacity(1)` for single-argument call sites (`JArgs`) |
| 29 | `ls.java_ops` (`sem/java_ex.blood:117`) | **155,136** | **0.65%** | 24.3 MiB | 165 | 97% | Allocates `Ops.at: Vec<(u64, u64)>` for every binary expression (usually 1 operator) |
| 30 | `ls.java_subst` (`sem/java.blood:590`) | **146,432** | **0.61%** | 11.0 MiB | 78 | 74% | Allocates `Vec<Ty>` during type-variable substitution |
| 31 | `ls.JFlow.go` (`sem/java_flow.blood:482`) | **139,776** | **0.58%** | 72.8 MiB | 546 | 96% | `f.exits.push(...)` grows `JFlow.exits` |
| 32 | `ls.Index.name` (`idx/index.blood:242`) | **139,264** | **0.58%** | 9.0 MiB | 67 | 97% | Allocates `str` via `bytes.to_str` to inspect symbol name |
| 33 | `ls.Q.global` (`sem/scope.blood:528`) | **133,632** | **0.56%** | 17.6 MiB | 138 | 76% | Retains/clones `Hit` (`Buf<Ty>`) on scope lookup |
| 34 | `ls.Q.put_range` (`sem/java.blood:4341`) | **131,072** | **0.55%** | **442.8 MiB** | 3542 | 0% | `q.range_tys.push(t.clone())` + `q.range_at.push` (183.7 MiB) grow per-file without reserve |
| 35 | `gen.Gen.row_class` (`gen/anno.blood:967`) | **130,048** | **0.54%** | 8.9 MiB | 72 | 100% | Calls `from_utf8_lossy(cp.text_of(...))` *before* checking if the bytes contain `'$'` |
| 36 | `ls.java_commas` (`sem/java.blood:243`) | **124,928** | **0.52%** | 7.6 MiB | 64 | 60% | Allocates `Vec<u64>` of comma positions for multi-arg calls |
| 37 | `ls.Q.range_ty` (`sem/java.blood:4328`) | **123,904** | **0.52%** | 12.2 MiB | 103 | 98% | Clones `q.range_tys[k]` (`Ty`) on cache hit |
| 38 | `ls.Index.chain` (`idx/index.blood:899`) | **122,368** | **0.51%** | 7.5 MiB | 64 | 96% | Allocates `Vec<u32>` for enclosing chain |
| 39 | `ls.Q.fl_x` (`sem/java_flow.blood:366`) | **121,856** | **0.51%** | 3.7 MiB | 32 | 99% | Small `Vec` growth in flow analysis |
| 40 | `ls.Q.jc_x_in` (`sem/java_check.blood:1294`) | **121,856** | **0.51%** | 4.8 MiB | 41 | 64% | Small `Vec` growth in expression checking |

### Additional Notable High-Byte Sites (outside top 40 by count)
- **`gen.inner_flags` (`gen/class.blood:24`)**: **134.34 MiB** (30,720 allocs, avg 4,586 B) — uses `q.w.class_facts.lookup(r.file)` which **deep-clones the entire `ClassFacts` struct** instead of `get_view(r.file)`!
- **`ls.JCheck.met` (`sem/java_throw.blood:47`)**: **290.84 MiB** (113,152 allocs, avg 2,695 B) — `c.hits.insert` growing map + cloning `h.ty.args`.
- **`ls.Q.jk_put_hit` (`sem/java_keep.blood:434-435`)**: **295.9 MiB** (122,880 allocs) — growing hit cache vectors.
- **`ls.Q.jk_put_ty` (`sem/java_keep.blood:349-350`)**: **179.8 MiB** (39,424 allocs) — growing type cache vectors.
- **`ls.lex` (`syn/lex.blood:622`)**: **356.0 MiB** (8,192 allocs) — token buffer growth.
- **`ls.collect_uses` (`syn/parser.blood:0`)**: **160.8 MiB** (3,072 allocs).
- **`ls.parse_impl` (`syn/parser.blood:363`)**: **144.0 MiB** (3,072 allocs).
- **`ls.JP.done` (`sem/java_tree.blood:218,220`)**: **235.5 MiB** (37,888 allocs).

---

## 5. Planned Top 15 Patches (In Progress)

1. **`gen/reach.blood` (`Gen.number`) + `gen/level.blood` (`Gen.no_newer`)**: eliminate `kids(a, n)` heap allocations by indexing `a.c.tree.kid(n, i)` directly (~4.7M allocs / ~20% of all allocs!).
2. **Remaining hot `kids(a, n)` callers in `gen/` (`stmt.blood`, `expr.blood`, `flow.blood`, `gen.blood`, `anno.blood`)**: eliminate `kids(a, n)` where `a.c.tree.kid(n, i)` works directly.
3. **`gen/gen.blood` (`class_name`, `Gen.cname`)**: fast-path `JK_INST` directly via `jattr_binary` (skip `jty_to` + `ja_desc` `"L...;"` + strip-slice clone) and only `s.clone()` when `!g.mentioned.contains(s)` (~2.8M allocs / ~11.6%!).
4. **`sem/java.blood` (`java_type_at:5118`)**: compute FNV-1a hashes `(ph, h)` incrementally from `cx.src`/`cx.toks` and call `q.java_find(ph, h, cx.file)` directly without building `dotted` string (~1.77M allocs / 7.4%!).
5. **`sem/java.blood` (`java_ref_in:4737` & `java_written:436`)**: hash tokens directly to call `q.java_find(ph, t.h, cx.file)` before falling back to string concatenation, and pre-reserve `java_written` (~1.16M allocs / 4.8%!).
6. **`idx/class_facts.blood` + `gen/class.blood` (`Gen.bridged:704`)**: add `ClassFacts.has_hidden(sym, name, desc) -> bool` comparing raw byte slices directly (~446k allocs, **282 MiB**!).
7. **`gen/class.blood` (`inner_flags:24`)**: change `q.w.class_facts.lookup(r.file)` -> `get_view(r.file)` (1-word fix, **134.3 MiB**!).
8. **`sem/java_decl.blood` (`jc_decl:659, 1107`)**: check method arity (`pmin`/`pmax`) *before* cloning `self_args`/`kin[..].args` (~662k allocs!).
9. **`sem/java_over.blood` (`java_set:2190-2192`, `java_merge_j:1528`)**: pre-reserve `s.off` and `s.len` with `s.cs.len()` (or combine into single `Vec`), reserve `s.cs` (~470k–710k allocs!).
10. **`gen/anno.blood` (`Gen.row_class:967`)**: scan raw `g.w.cp.text_of(...)` bytes for `'$'` (`36u8`) before calling `from_utf8_lossy` (~130k allocs!).
11. **`sem/java_ex.blood` (`java_ops:117`)**: store first operator inline in `Ops` (`first: (u64, u64), n: u32`) so single-operator binary expressions make 0 heap allocations (~155k allocs!).
12. **`sem/java.blood` (`java_params_of:2109`, `java_sig:2049`) + `gen/gen.blood` (`note_member`)**: avoid cloning `Vec<Ty>` where a view or `JPool` id (`java_params_j` / `java_sig_j`) suffices (~1.34M allocs!).
13. **`sem/java_attr.blood` (`ja_desc:1588`, `jattr_method_desc:1598`, `jattr_binary:1615`)**: pre-reserve descriptor string (`with_capacity(64)`) and add `jattr_binary_into(r, mut o)` using `q.jt.bins.get_view(r)` so `ja_desc` appends directly without cloning `n`!
14. **`sem/java.blood` (`put_range:4340-4341`, `java_ref:4586`)**: pre-reserve `range_at`/`range_tys` and `jref_keys`/`jref_vals` (cuts **1.12 GiB** of realloc churn!).
15. **`sem/java_over.blood` (`java_argv:53`, `java_commas:243`)**: inline 1-arg `JArgs` (avoid `Vec.with_capacity(1)` for 1-arg calls, ~157k allocs / 58.6 MiB!).
