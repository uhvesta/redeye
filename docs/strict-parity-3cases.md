# Strict Parity 3 Cases Investigation (`5182e43`)

Investigation of the 3 `tools/parity.py --strict --code` mismatches (12 results across JDK 17/21/24/25; `exact insns 5,973/5,985`, `exact lines 5,973/5,985` on base `5182e43`).

> **Note:** Prepared in a pure-authoring pass. Blood, `bb.sh`, `javac`, `javap`, and `redeye` were **not** executed; changes are uncompiled and unrun.

---

## 1. `java8_codegen/Ternaries` — Fixed

- **Source:** [Ternaries.java](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/tools/parity_cases/java8_codegen/Ternaries.java#L15)
  ```java
  ty(t ? null == null ? 1 : 2 : 3L)
  ```
- **Symptom:** `redeye` emitted `ICONST_1; I2L` instead of `LCONST_1` for the inner conditional `null == null ? 1 : 2` when widened to `long` (and boxed to `Long`).
- **Root cause:**
  1. Per JLS 15.28, `null == null` is **not** a compile-time constant expression, so `langserve`'s `jattr_const` returns `.None` for both `null == null` and `null == null ? 1 : 2` (`engine/sem/java_attr.blood:1430`).
  2. When the outer `J_COND` (`long`) lowers its true arm `null == null ? 1 : 2` with `want = JT_LONG`, `Gen.expr` ([expr.blood](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/gen/expr.blood#L148-L151)) calls `Gen.by_arm` ([expr.blood](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/gen/expr.blood#L170-L185)).
  3. `Gen.by_arm` called `chosen(...)` ([homes.blood](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/gen/homes.blood#L92-L98)), which treats `null == null` and `null != null` as `.Some(same)`, instead of `settled(...)` ([homes.blood](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/gen/homes.blood#L101-L109)), which returns `.None`.
  4. Recursing into the literal `1` returned `false`, leaving `g.arm = JT_UNK`, so the inner conditional emitted `ICONST_1` as `JT_INT` and `Gen.expr` appended `I2L` via `g.coerce`.
  5. This regression was introduced in `b0ff7f0` when `Gen.by_arm` was added.
- **Fix:**
  - Changed `chosen(...)` to `settled(...)` in `Gen.by_arm` at [expr.blood](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/gen/expr.blood#L180-L184).
  - Kept `chosen(...)` on the `J_PAREN` guard ([expr.blood](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/gen/expr.blood#L176)) so `(null == null ? 1 : 2)` behaves consistently with the unparenthesized form, and kept `chosen(...)` in `J_COND` lowering ([expr.blood](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/gen/expr.blood#L276)) so `null == null` still skips emitting the dead comparison, line number, and false branch.
  - `ON ? i : f` (`CondConstNumeric.java`) and pattern-binding conditionals (`CondPatternNumeric.java`) are unaffected because `settled` still matches JLS 15.28 constant/settled conditions and `g.opens(a, id)` still guards pattern-binding conditionals.
- **Unit test:** Added `gen/null_eq_null_ternary_widens_arms_directly` in [gen_tests.blood](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/gen/gen_tests.blood#L58-L64) asserting `1a9900070aa70006` (`iload_0; ifeq +7; lconst_1; goto +6`) for both unparenthesized and parenthesized `null == null ? 1 : 2 : 3L`, and `1a99000709a70006` (`lconst_0`) for `null != null ? 2 : 0 : 3L`.
- **Follow-up to verify when running `javac`:** Check whether `double d = null == null ? i : f;` (non-constant `int` variable arm widened via `float` to `double`) matches `i2d` or `i2f; f2d` under `javac`.

---

## 2. `java8_codegen/WideJumps` & `java8_codegen/WideJumpsTry` — Documented (No Code Change)

- **Sources:**
  - [WideJumps.java](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/tools/parity_cases/java8_codegen/WideJumps.java#L7-L1306): 1,300 sequential one-armed `if (s == k) s += 3*k;` statements inside a `for` loop whose jump distances exceed 32,767 bytes (`NeedsWideJumps` -> `fat: true`).
  - [WideJumpsTry.java](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/tools/parity_cases/java8_codegen/WideJumpsTry.java#L8-L1407): 1,400 sequential one-armed `if (s < 0) s = -s;` statements inside a `try` block inside a `for` loop (`fat: true`).
- **Symptom:**
  - `javac` emits a redundant `GOTO ->54` after `IINC 2+0` (in `WideJumps`) / after `LSTORE_3` (in `WideJumpsTry`) before falling through to the next statement.
  - Jump targets are shifted accordingly (`26053` vs `24753` in `WideJumps`, a difference of exactly `1300` instructions — matching the 1,300 one-armed `if` statements in lines 7..1306).
  - Note: [ClassParity.java](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/tools/ClassParity.java#L164-L177) renders `GOTO_W` as `GOTO` and indexes both branch targets and `LineNumberTable` entries by **instruction index** (not byte offset), so the extra instructions also explain the `exact lines` mismatch on the same two cases.
- **Exact code locations in `redeye`:**
  - [stmt.blood](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/gen/stmt.blood#L68-L84) (`J_IF` lowering): line 76 only calls `out = g.m.branch(redeye.classfile.OP_GOTO)` when `ks.len() > 2` (i.e., when an `else` branch is present). One-armed `if` statements fall straight through to `g.m.land_here(no)` with no trailing `GOTO`.
  - [method.blood](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/classfile/method.blood#L1426-L1457) (`MethodBuilder.branch`) and [method.blood](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/classfile/method.blood#L1498-L1508) (`MethodBuilder.goto_insn`): when `m.fat` is `true`, conditional branches emit `negate_jump(op) +8; goto_w <target>` and set `m.fixed = m.here()`, and unconditional jumps emit 5-byte `OP_GOTO_W`.
  - [method.blood](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/classfile/method.blood#L1659-L1683) (`MethodBuilder.drop_last_goto`): only drops a trailing 3-byte `OP_GOTO` when `m.fixed != end`; it never drops `OP_GOTO_W`.
  - [method.blood](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/classfile/method.blood#L1459-L1496) (`MethodBuilder.branch_goto`): if `m.waiting != 0` when a `goto` is emitted, it retargets the waiting jumps and (if `m.alive`) emits another `goto`.
  - [gen.blood](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/gen/gen.blood#L669) / [gen.blood](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/gen/gen.blood#L756): retries the method with `fat: true` on `.NeedsWideJumps`.
- **Why no change was made here:**
  - Without running `javac`/`javap`/`parity.py --strict`, we cannot verify whether emitting `out = g.m.branch(OP_GOTO)` for one-armed `if` in `fat: true` mode is exact across all edge cases:
    1. Empty `then` bodies (`if (c) {}`), where `m.fixed == end`.
    2. Nested one-armed `if` statements (`if (a) { if (b) s; }`), where `branch_goto` could retain the inner `goto_w` and emit a second one.
    3. The trailing `if (t != null) s += t.length();` right before `catch`/`finally` at [WideJumpsTry.java](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/tools/parity_cases/java8_codegen/WideJumpsTry.java#L1408).
    4. Line-number placement interaction with `g.m.hush()` ([stmt.blood](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/gen/stmt.blood#L81)) and `m.held` ([method.blood](file:///home/antigravity/redeye-work/wt2/redeye-strict-parity/classfile/method.blood#L1469)).
  - Both cases already pass standard `parity.py`, `--cross-check`, verifier, linking, and runtime output checks; only `--strict` sees the redundant `goto_w -> next`.
- **Next step when tool execution is enabled:**
  - Run `javap -c -l` on `WideJumps` (around `IINC 2+0` and lines 1307-1308) and `WideJumpsTry` (around `LSTORE_3` and line 1408-1409) to confirm exact `goto_w` placement in `fat: true` methods, and test emitting `out = g.m.branch(OP_GOTO)` for one-armed `J_IF` when `fat` is true (with appropriate care for nested `if` and `try` exits).
