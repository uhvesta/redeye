# Redeye Scaling Report

- **Binary tested**: `redeye-9` (copied from `$REDEYE_WORK/incwork/redeye-9`), invoked with `--release 21 -nowarn -proc:none`.
- **Baseline compiler**: `javac 24.0.2` (`--release 21 -nowarn -proc:none`).
- **Metrics**:
  - **redeye**: CPU instructions retired (`instructions retired` from `/usr/bin/time -l`), which is load-invariant.
  - **javac**: CPU seconds (`user + sys` from `/usr/bin/time -l`).
  - **Growth exponent**: Primary sort key is the **last-step native exponent** $\log_2(I(2s) / I(s))$ over the largest consecutive pair of native (`Hottest`) runs, which minimizes distortion from fixed startup overhead (~60–120M instructions for redeye, ~0.85–1.0s for cold `javac`). The OLS log–log slope across all native sizes is shown alongside it. Ties are broken by **instructions per source byte** at the largest native size.
  - Values marked with `*` hit a **`Hottest -> Normal` native refusal** (redeye fell back to spawning `javac`; on macOS, `/usr/bin/time -l` `instructions retired` measures only the parent `redeye-9` process up to/during fallback, not the child `javac` process).
- **Generator & harness**: [gen_bench.py](file://$REDEYE_WORK/neon/scale/gen_bench.py) (46 kinds, 45 valid Java inputs + 1 invalid forward-reference check), raw data in [results_all.json](file://$REDEYE_WORK/neon/scale/results_all.json), profiles in `prof/*.sample`.

---

## 1. Full Scaling Table (46 Kinds, Sorted by Worst Exponent, then Instr/Byte)

| Kind | Base n | n | 2n | 4n | 8n | Redeye exp (last / OLS) | javac exp | Instr/byte | Notes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `nested_generic_calls` | 8 | 318.3M | 2316.1M | 6704.5M* | 18162.7M* | 2.86 / 2.86 | 0.15 | 14,209,291 | n=32: refused(param-ty); n=64: refused(param-ty) |
| `diamond_interfaces` | 4 | 72.9M | 87.5M | 565.2M | TIMEOUT | 2.69 / 1.48 | 0.31 | 254,133 | n=16: javac timeout (>30s); n=32: redeye timeout (>30s) |
| `cond_depth` | 32 | 111.7M | 157.2M | 749.9M | 78.9M* | 2.25 / 1.37 | 0.13 | 329,036 | n=256: refused(syntax) |
| `inheritance_chain` | 50 | 126.2M | 221.6M | 585.8M | 2676.3M | 2.19 / 1.46 | 0.50 | 123,810 | Also refuses at n=500 (`'f0' is not declared here`) |
| `overloads` | 50 | 197.5M | 474.8M | 1655.1M | 7145.6M | 2.11 / 1.73 | 0.53 | 198,258 |  |
| `chained_streams` | 25 | 254.1M | 485.8M | 1472.6M | 5503.1M | 1.90 / 1.49 | 0.28 | 881,482 |  |
| `nested_calls` | 32 | 204.7M | 461.8M | 1321.2M | 4384.9M | 1.73 / 1.48 | 0.08 | 5,063,417 |  |
| `generic_depth` | 16 | 3649.9M | 10751.6M | 32817.4M | TIMEOUT | 1.61 / 1.58 | 0.85 | 28,913,978 | n=128: redeye timeout (>30s); n=128: javac timeout (>30s) |
| `try_catch_chain` | 50 | 278.4M | 1106.5M | 3050.5M | 9187.9M | 1.59 / 1.66 | 1.29 | 263,392 | Peak step exp 1.99; refuses at n=900 (`throws clause`) |
| `string_concat` | 100 | 96.7M | 119.4M | 228.3M | 651.9M | 1.51 / 0.92 | -0.02 | 91,173 |  |
| `sealed_exhaustive` | 50 | 174.8M | 307.1M | 639.3M | 1664.9M | 1.38 / 1.08 | 0.45 | 43,724 |  |
| `chained_calls` | 100 | 146.6M | 203.0M | 475.2M | 1142.3M | 1.27 / 1.01 | 0.01 | 347,530 |  |
| `imports_wildcard` | 50 | 89.5M | 117.1M | 161.5M | 353.3M | 1.13 / 0.64 | 0.12 | 59,360 |  |
| `wide_interfaces` | 50 | 123.4M | 187.3M | 321.4M | 699.5M | 1.12 / 0.83 | 0.43 | 21,382 |  |
| `imports_single` | 100 | 128.6M | 142.4M | 229.5M | 497.0M | 1.11 / 0.65 | 0.09 | 41,585 |  |
| `switch_pattern` | 50 | 153.5M | 239.8M | 418.0M | 881.6M | 1.08 / 0.84 | 0.25 | 28,823 |  |
| `switch_enum` | 100 | 87.8M | 107.6M | 155.3M | 311.3M | 1.00 / 0.60 | 0.22 | 9,550 |  |
| `nested_classes` | 100 | 185.9M | 294.9M | 574.5M | 1108.3M | 0.95 / 0.87 | 0.42 | 22,077 |  |
| `anon_classes` | 50 | 164.2M | 199.9M | 339.1M | 649.4M | 0.94 / 0.67 | 0.40 | 16,502 |  |
| `annotations` | 50 | 126.2M | 188.4M | 289.5M | 542.9M | 0.91 / 0.69 | 0.22 | 13,676 |  |
| `one_file_n_classes` | 50 | 123.4M | 181.3M | 314.0M | 582.4M | 0.89 / 0.75 | 0.41 | 28,235 |  |
| `nested_lambdas` | 4 | 78.2M | 92.7M | 170.6M | 338.9M* | 0.88 / 0.56 | 0.32 | 404,373 | n=32: refused(sam-ty) |
| `methods` | 200 | 89.8M | 110.6M | 169.9M | 304.2M | 0.84 / 0.59 | 0.20 | 4,680 |  |
| `statements` | 500 | 118.5M | 173.9M | 289.2M | 510.9M | 0.82 / 0.71 | 0.05 | 4,604 |  |
| `lambdas` | 100 | 101.6M | 135.3M | 216.2M | 381.7M | 0.82 / 0.64 | 0.22 | 5,908 |  |
| `n_files_one_pkg` | 50 | 151.7M | 225.2M | 412.3M | 716.0M | 0.80 / 0.76 | 0.57 | 25,774 | vs `files_n_packages` (1008M) & `one_file_n_classes` (582M) |
| `imports_static` | 100 | 67.8M | 71.3M | 90.4M | 153.0M | 0.76 / 0.39 | 0.06 | 7,993 |  |
| `files_n_packages` | 50 | 182.1M | 300.6M | 597.4M | 1008.4M | 0.76 / 0.84 | 0.52 | 34,930 | ~1.41x cost of `n_files_one_pkg` at n=400 |
| `const_deps` | 100 | 104.7M | 91.0M | 124.3M | 205.0M | 0.72 / 0.34 | 0.14 | 6,784 |  |
| `locals` | 200 | 75.1M | 89.5M | 125.8M | 206.1M | 0.71 / 0.49 | 0.30 | 4,030 |  |
| `long_lines` | 500 | 82.9M | 103.2M | 146.9M | 237.0M | 0.69 / 0.51 | 0.10 | 5,519 |  |
| `string_literals` | 500 | 94.6M | 113.7M | 151.8M | 230.8M | 0.60 / 0.43 | 0.07 | 1,319 |  |
| `classpath_n_jars` | 50 | 85.5M | 110.7M | 182.0M | 267.0M | 0.55 / 0.56 | 0.13 | 4,106,933 | High instr/byte because main `.java` is only 65 bytes |
| `enum_constants` | 100 | 64.1M | 67.4M | 79.7M | 115.0M | 0.53 / 0.28 | 0.25 | 14,531 |  |
| `fields` | 200 | 112.0M | 81.2M | 97.3M | 136.7M | 0.49 / 0.11 | 0.12 | 4,143 |  |
| `switch_string` | 100 | 82.0M | 90.6M | 107.9M | 149.0M | 0.47 / 0.28 | 0.14 | 4,670 |  |
| `switch_int` | 200 | 67.6M | 75.3M | 89.0M | 119.1M | 0.42 / 0.27 | 0.18 | 2,118 |  |
| `nested_classes_depth` | 16 | 76.6M | 99.2M | ERROR | ERROR | 0.37 / 0.37 | 0.05 | 34,491 | n=64, 128: OS 255-byte filename limit (both compilers) |
| `array_init` | 500 | 65.5M | 73.1M | 82.7M | 106.7M | 0.37 / 0.23 | 0.16 | 4,648 |  |
| `expr_depth` | 64 | 64.8M | 76.7M | 68.7M* | 79.9M* | 0.24 / 0.24 | 0.09 | 92,009 | n=256, 512: refused(syntax) |
| `big_comments` | 64 | 64.0M | 64.2M | 68.7M | 78.2M | 0.19 / 0.10 | -0.02 | 149 |  |
| `block_depth` | 32 | 64.0M | 65.2M | 72.4M | 81.1M | 0.16 / 0.12 | 0.02 | 14,120 |  |
| `records` | 25 | 62.4M | 64.0M | 68.6M | 75.4M | 0.14 / 0.09 | 0.07 | 26,462 |  |
| `type_params` | 50 | 80.4M | 87.8M | 122.4M | 122.1M | -0.00 / 0.23 | 1.08 | 10,765 |  |
| `if_else_chain` | 100 | 76.0M | 76.6M* | 68.3M* | 71.1M* | N/A | 0.22 | 21,505 | n=200: refused(init-flow); n=400, 800: refused(syntax) |
| `const_deps_rev` | 100 | ERROR | ERROR | ERROR | ERROR | N/A | N/A | N/A | Illegal forward static-field ref (rejected by both) |

---

## 2. Crashes, Stack Overflows, Timeouts, and Native Refusals

- **Crashes / Stack Overflows**: **None.** Redeye never segfaulted or overflowed the stack on any of the 46 kinds, because recursive passes guard depth explicitly and convert deep inputs into `Hottest -> Normal` refusals.
- **Timeouts (>30s)**:
  - `diamond_interfaces`: `javac` timed out at `n=16`; `redeye` compiled `n=16` in 565M instructions and timed out at `n=32` (`O(2^n)` in `bridge_order`).
  - `generic_depth`: both `redeye` and `javac` timed out at `n=128` (`redeye` burned 32.8B instructions at `n=64`).
- **Native Refusals (`Hottest -> Normal`, falling back to `javac`)**:
  1. `cond_depth` (`n=256`) and `expr_depth` (`n=256, 512`): `syntax` — hit `if p.deep > 400 { p.fail(); ... }` in [java_tree.blood](file://$REDEYE_WORK/incls/engine/syn/java_tree.blood#L311) (each parenthesized subexpression increments `p.deep` twice, so depth ~200 marks `shape.broken = true` -> `syntax` refusal in [typed.blood](file://$REDEYE_WORK/inc/cli/typed.blood#L538)).
  2. `if_else_chain` (`n=200`): false diagnostic `variable r might not have been initialized` — [java_flow.blood](file://$REDEYE_WORK/incls/engine/sem/java_flow.blood#L349) stops recursing at `if f.deep > 150 { return }`, missing the final `else r = -1;`. At `n=400, 800`, it hits `if p.deep > 300 { p.fail(); ... }` in [java_tree.blood](file://$REDEYE_WORK/incls/engine/syn/java_tree.blood#L751) (`syntax`).
  3. `nested_generic_calls` (`n=32, 64`): `parameter type not certain` in [gen/expr.blood](file://$REDEYE_WORK/inc/gen/expr.blood#L668-L670) because `Q.java_argv` caps inference at `!q.over(12)` ([java_over.blood](file://$REDEYE_WORK/incls/engine/sem/java_over.blood#L48)). Crucially, redeye still burns **6.7B / 18.2B instructions** before refusing and spawning `javac`!
  4. `nested_lambdas` (`n=32`): `function type not certain` in [gen/lambda.blood](file://$REDEYE_WORK/inc/gen/lambda.blood#L55-L63).
  5. `inheritance_chain` (`n=500, 700`, observed during profiling): false `'f0' is not declared here` — `Q.java_line` truncates superclass chains at `if q.over(60)` ([java.blood](file://$REDEYE_WORK/incls/engine/sem/java.blood#L762)).
  6. `try_catch_chain` (`n=900`, observed during profiling): `throws clause` in [gen/class.blood](file://$REDEYE_WORK/inc/gen/class.blood#L772).

---

## 3. Profiles and Root-Cause Code Analysis of the Ten Worst Kinds

Each of the 10 worst kinds was profiled with `sample` (`1ms` interval, saved in `prof/<kind>.sample`), and the hot functions were traced in `$SP/incls` (engine) and `$SP/inc` (redeye).

### 1. `nested_generic_calls` (exp **2.86** native, 14.2M instr/B at n=16; 18.2B instr + refusal at n=64)
- **Profile** ([nested_generic_calls.sample](file://$REDEYE_WORK/neon/scale/prof/nested_generic_calls.sample), `n=64`, 5,308 samples):
  - Top inclusive: `Q.expr` (4,870) -> `Q.java_ex` (4,852) -> `Q.java_binds` (4,685, `java.blood:2529`) -> `Q.java_call` (3,239, `java.blood:3992`) -> `Q.java_argv` (2,623, `java_over.blood:57`) -> `Q.java_binds_in` (2,530, `java.blood:2656`) -> `Q.java_arg` (2,472, `java_over.blood:198`).
  - Top self (excluding `__ulock_wait2` / `__recvfrom` waiting on fallback `javac`): `Q.jk_fits` (**770**), `Q.java_binds_in` (130), `java_count` (129), `Q.jk_ty` (127), `jk_last` (117), `Q.java_want` (102), `JBloom.set_bit` (96), `JDep.found` (80).
- **Why**: For `id(id(...id(x)...))`, inferring `T` for each `id(...)` via `Q.java_binds` ([java.blood](file://$REDEYE_WORK/incls/engine/sem/java.blood#L2529)) evaluates both the inner argument (`Q.java_argv` -> `Q.expr`) and the outer target type (`Q.java_target`), pushing each call token onto `Q.busy` and incrementing `Q.nesting`. Because every nesting level has a different `Q.busy` stack and `Q.nesting`, the context-sensitive memo cache `JKept` ([java_keep.blood](file://$REDEYE_WORK/incls/engine/sem/java_keep.blood#L80-L120)) accumulates long per-token `JCond` linked lists that `Q.jk_fits` scans linearly, and overflows its `JK_FULL = 1500` cap, causing repeated exponential/super-quadratic re-evaluation before hitting `!q.over(12)` and refusing.

### 2. `diamond_interfaces` (exp **2.69** -> **O(2^n)**, timeout at n=32)
- **Profile** ([diamond_interfaces.sample](file://$REDEYE_WORK/neon/scale/prof/diamond_interfaces.sample), `n=21`, 526 samples):
  - Top self: `redeye.gen.bridge_order` (**99**, `class.blood:545-547`), `_tlv_get_addr` (39), `Q.java_bases` (20), `Q.java_self` (18).
- **Why**: In [gen/class.blood](file://$REDEYE_WORK/inc/gen/class.blood#L544-L548):
  ```blood
  fn bridge_order(mut q: langserve.Q, r: langserve.Ref, mut out: Vec<langserve.Ref>) needs { langserve.Stop } {
      let (up, ifs) = bases_of(mut q, r)
      if up is .Some(b) { add_once(b, mut out); bridge_order_ifaces_last(mut q, b, mut out) }
      for b in ifs { add_once(b, mut out); bridge_order(mut q, b, mut out) }
  }
  ```
  `add_once` prevents duplicates in `out`, **but `bridge_order` recurses into `b` unconditionally even when `b` was already in `out`**. On a diamond DAG `A_k, B_k extends A_{k-1}, B_{k-1}`, `bridge_order` traverses all $2^n$ paths instead of $O(V + E)$ nodes.

### 3. `cond_depth` (exp **2.25** native -> **O(n^2)**, refuses `syntax` at n=256)
- **Profile** ([cond_depth.sample](file://$REDEYE_WORK/neon/scale/prof/cond_depth.sample), 12 methods × depth 180, 2,846 samples):
  - Top inclusive (recursive): `Q.ja_sort` (**56,288**, `java_attr.blood:339`), `Q.jattr_ty` (23,697, `java_attr.blood:135`), `Q.ja_poly` (23,373, `java_attr.blood:319`), `Q.ja_alone` (23,355, `java_attr.blood:393`).
  - Top self: `Q.ja_sort` (**620**), `Q.jattr_ty` (455), `Q.ja_give` (373), `std.seek` (283), `_tlv_get_addr` (209), `buf_free_bytes` (161), `java_rank_of` (133), `buf_grow_val` (128), `ja_arms` (67).
- **Why**: In [java_attr.blood](file://$REDEYE_WORK/incls/engine/sem/java_attr.blood#L311-L358), `Q.ja_poly` calls `Q.ja_sort` for every `J_COND` node, and `Q.ja_sort` recursively walks **every nested `J_COND` arm without memoization**, allocating a fresh `Vec<u32>` in `ja_arms` at each level. For a right-nested ternary chain of depth $n$, `ja_sort` is called on all $n$ nodes and traverses all remaining $n - k$ levels each time, giving $O(n^2)$ work and allocations.

### 4. `inheritance_chain` (exp **2.19** -> **O(n^3)**, 2.68B instr at n=400, refuses at n=500)
- **Profile** ([inheritance_chain.sample](file://$REDEYE_WORK/neon/scale/prof/inheritance_chain.sample), 5 chains × depth 400, 16,575 samples):
  - Top self: **`redeye.gen.Gen.bridges`: 15,575 / 16,575 samples (94.0% of total CPU)**! Next highest: `bridge_order_ifaces_last` (129), `Q.java_line` (65), `Gen.plain_ctor` (65).
- **Why**: In [gen/class.blood](file://$REDEYE_WORK/inc/gen/class.blood#L608-L615), for each class $C_k$ being emitted, `Gen.bridges` iterates over all $k$ superclasses `u in ups`, and for **each** superclass `u` linearly scans **every symbol in `u`'s entire file**:
  ```blood
  for u in ups {
      ...
      let i = q.w.x.files[u.file.to_u64()].file.syms.len()
      while i > 0 {
          i -= 1
          let z = q.w.x.files[u.file.to_u64()].file.syms[i]
          if z.parent != u.sym ... { continue }
  ```
  With $n$ classes in one file (`file.syms.len() = \Theta(n)`), emitting all $n$ classes takes $\sum_{k=0}^{n-1} k \cdot \Theta(n) = \Theta(n^3)$ iterations!

### 5. `overloads` (exp **2.11** -> **O(n^3)**, 7.15B instr at n=400)
- **Profile** ([overloads.sample](file://$REDEYE_WORK/neon/scale/prof/overloads.sample), `n=600`, 2,687 samples):
  - Top self: **`Q.java_merge_j` (734)**, `__open` (208), `Q.java_params_of` (145), `_tlv_get_addr` (121), `std.seek` (106), `lex` (100), `Q.java_below` (77), `Q.java_line` (71), `Q.jty_to` (53).
- **Why**: In [java_over.blood](file://$REDEYE_WORK/incls/engine/sem/java_over.blood#L1494-L1531), every time an overload candidate `c` of `foo` is collected for a call site, `Q.java_merge_j(mut out, c)` linearly scans `for i in 0..out.len()` checking override deduplication against every previously collected overload of `foo` (even same-class overloads `it == me`, which still pay the full `O(|out|)` loop). Collecting $n$ overloads costs $O(n^2)$ **per call site**, and with $n$ calls `foo(new C_i())` this becomes **$O(n^3)$** total.

### 6. `chained_streams` (exp **1.90** -> **O(n^2)**, 5.50B instr at n=200)
- **Profile** ([chained_streams.sample](file://$REDEYE_WORK/neon/scale/prof/chained_streams.sample), `n=350`, 3,294 samples):
  - Top inclusive: `Q.java_ref` (462, `java.blood:4567`), `Gen.lambdas_in` (346, `lambda.blood:44`), `Q.java_range` (243, `java.blood:4308`), `Q.java_ref_in` (243, `java.blood:4718`), `Q.java_target` (228, `java.blood:3752`), `Q.java_target_in` (227, `java.blood:3947`), `Q.ja_cap` (216, `java_attr.blood:1837`).
  - Top self: `_tlv_get_addr` (678), `__blood_retain_t_Buf_Ty` (104), `back_group` (101), `__blood_schedule_clone` (98), `buf_copy_val_aligned` (87), `Q.java_sam` (86), `__blood_drop_t_Buf_Ty` (85), `buf_free_bytes` (81).
- **Why**: In [java.blood](file://$REDEYE_WORK/incls/engine/sem/java.blood#L4704-L4718), resolving the $k$-th `.map(x -> x + k)` calls `receiver_start(cx.toks, dot - 1, .Java)` which walks backwards via `back_group` over all $k$ preceding `.map(...)` calls ($O(k)$ per call -> $O(n^2)$ total), and then calls `Q.java_range(cx, s, dot)` on the entire prefix `[s, dot)`. When lambda target-type inference (`Q.java_target` / `Q.java_sam`) triggers different `Q.busy`/`Q.nesting` contexts or evicts `JKept` (`JK_FULL = 1500`), `Q.java_range` re-evaluates the receiver prefix and clones `Buf<Ty>` repeatedly.

### 7. `nested_calls` (exp **1.73** -> **O(n^2)**, 5.06M instr/B, 4.38B instr at n=256)
- **Profile** ([nested_calls.sample](file://$REDEYE_WORK/neon/scale/prof/nested_calls.sample), 15 methods × depth 256, 20,521 samples):
  - Top self: **`Q.java_argv` (3,542)**, **`java_count` (2,592)**, **`java_operand` (1,955)**, `Q.postfix` (1,678), `is_call_arg_expr` (1,546), `Q.java_arg_arms` (1,358), `back_group` (441), `argc` (359).
- **Why**: The type checker operates on flat token ranges `[a, b)` rather than the parsed `JTree`. For `f(f(...f(x)...))` of depth $n$, at every level $k$, `Q.java_argv` ([java_over.blood](file://$REDEYE_WORK/incls/engine/sem/java_over.blood#L45-L62)) calls `argc(cx.toks, lp)` and `past_group(cx.toks, lp)`, and `Q.java_arg` / `Q.java_ex` call `java_count`, `java_operand`, `is_call_arg_expr`, and `java_arg_arms`—each linearly scanning all $O(n - k)$ tokens inside `(...)`. Summing over $k = 1..n$ yields $O(n^2)$ token scanning.

### 8. `generic_depth` (exp **1.61**, **28.9M instr/B**, 32.8B instr at n=64, timeout at n=128)
- **Profile** ([generic_depth.sample](file://$REDEYE_WORK/neon/scale/prof/generic_depth.sample), `n=32`, 1,022 samples):
  - Top inclusive: `Q.expr` (1,173) -> `Q.java_ex` (1,168) -> `Q.java_new_expr_ty` (777 at `java.blood:5375`, 744 at `java.blood:5267`) -> `Q.java_target` (744, `java.blood:3752`) -> `Q.java_target_in` (580, `java.blood:3967`) -> `Q.java_ctor` (514) -> `Q.java_argv` (494).
  - Top self: `java_count` (**146**), `_tlv_get_addr` (144), `Q.jk_fits` (**118**), `past_group` (101), `argc` (39), `Q.java_new_expr_ty` (29), `Q.java_seen_into` (24), `Q.jk_ty` (24).
- **Why**: For `new Box<>(new Box<>(...new Box<>(1)...))`, `Q.java_new_expr_ty` ([java.blood](file://$REDEYE_WORK/incls/engine/sem/java.blood#L5267)) recurses inward to type the constructor argument (`q.expr`), and also calls `q.java_target` ([java.blood](file://$REDEYE_WORK/incls/engine/sem/java.blood#L5375)) which recurses outward via `Q.java_target_in` -> `Q.java_new_expr_ty` ([java.blood](file://$REDEYE_WORK/incls/engine/sem/java.blood#L3967)). Combined with $O(n)$ token-range scans (`java_count`, `past_group`, `argc`) and `JKept` cache misses (`Q.jk_fits` linear scans over `Q.busy`-dependent entries + `JK_FULL = 1500` eviction), plus copying depth-$n$ nested `Ty` trees, even `n=64` (1.1 KB of Java) takes **32.8 billion instructions**.

### 9. `try_catch_chain` (peak exp **1.99**, OLS **1.66** -> **O(n^3)**, 9.19B instr at n=400)
- **Profile** ([try_catch_chain.sample](file://$REDEYE_WORK/neon/scale/prof/try_catch_chain.sample), 5 methods × `n=450`, 20,603 samples):
  - Top self: **`Q.java_goes_in` (5,258)**, **`std.seek` (4,355)**, **`Q.java_goes` (3,664)**, **`Q.ex_try` (2,315)**, **`Q.java_below` (1,919)**, `Q.same_name` (1,398), `Q.java_line` (369).
- **Why**: In [java_throw.blood](file://$REDEYE_WORK/incls/engine/sem/java_throw.blood#L387-L415), `Q.ex_try` contains a **triple-nested loop**:
  ```blood
  for i in rs + 1..rs + 1 + cs {            // n catch clauses
      for j in 0..h.n.to_u64() - 1 {        // catch type t
          ...
          for e in inner {                  // n thrown exceptions from try body
              if e.who { continue }
              let gone = false
              for k in 0..before {          // up to n prior catch types (no break!)
                  if q.ex_under(e.ty, caught[k]) == FITS { gone = true }
              }
  ```
  For $n$ distinct thrown exceptions and $n$ catch clauses, this performs $\frac{1}{2} n^3$ subtype checks (`Q.ex_under` -> `Q.java_goes` -> `Q.java_goes_in` / `Q.java_below`), and doesn't even `break` when `gone` becomes `true`.

### 10. `string_concat` (exp **1.51** -> **O(n^2)**, 652M instr at n=800)
- **Profile** ([string_concat.sample](file://$REDEYE_WORK/neon/scale/prof/string_concat.sample), `n=4000`, 2,140 samples):
  - Top inclusive: **`Gen.parts` (3,467, `box.blood:65`)**, `Gen.lambdas_in` (511), `Gen.find_maps` (510), `Gen.find_trails` (509), `Gen.type_of` (146, `expr.blood:26`) -> `Q.jattr_ty` (143) -> `Q.expr` (143) -> `Q.java_ex` (72) -> `java_ops` (34).
  - Top self: **`java_operand` (283)**, **`Q.java_ex` (252)**, **`java_op` (215)**, `Q.java_lang` (164), `Q.expr` (147), `pk` (144), `std.seek` (133).
- **Why**: For `s + "p0" + "p1" + ... + "p{n-1}"`, the `+` AST is left-leaning of depth $n$. In [gen/box.blood](file://$REDEYE_WORK/inc/gen/box.blood#L62-L66), `Gen.parts` calls `g.type_of(mut q, cx, mut a, id)` on **every** internal `+` node (`s + "p0" + ... + "p_k"`). `type_of` calls `Q.jattr_ty` -> `Q.expr(cx, n.a, n.b)` -> `Q.java_ex` -> `java_ops`, which linearly scans all tokens in `[n.a, n.b)` (`java_operand` + `java_op`, $O(k)$ tokens) to find the lowest-precedence operator. Across $k = 1..n$, this rescans $\Theta(n^2)$ tokens.
