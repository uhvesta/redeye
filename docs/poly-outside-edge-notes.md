# Audit Notes: `poly_arg_key`, `Gen.poly_call`, and `Gen.outside`

Audited against `gen/expr.blood` (lines 525-540, 374-400, 849-906) and related callers (`gen/stmt.blood:67`, `gen/lambda.blood:495`), referencing only JLS and JVMS public specifications.

Pure cached unit tests were added in `gen/poly_outside_edge_tests.blood` (uncompiled/unrun in this pure-authoring pass). No existing `*_tests.blood` or `gen/expr.blood` files were modified at audit time.

> Update (commit `05864c2`): Items 1–5 and 7 below have been fixed in `gen/expr.blood`, `gen/stmt.blood`, and `gen/lambda.blood` (covered by `gen/poly_outside_fixes_tests.blood` and updated assertions in `gen/poly_outside_edge_tests.blood`). Item 6 remains open pending JDK parity verification.

## Verified Behaviors

1. **Nested type-variable arrays (`E[][]`)** — `poly_arg_key` (`gen/expr.blood:860-863`) recurses on `t.args[0]` after appending `"["`. `E[][]` produces `"[[TE;"` (now `"[[T<file>:<sym>:<ptr>:E;"` after `05864c2`), staying distinct from `Object[][]` (`"[[Ljava/lang/Object;"`), `String[][]` (`"[[Ljava/lang/String;"`), and `E[]`, while deduplicating repeated `E[][]` calls.
2. **Parameterized-type arrays (`List<E>[]`)** — For `List<E>[]` and `List<E>[][]`, `poly_arg_key` pushes `"["` (or `"[["`) and then falls through to `erased(mut q, t)` for the `TY_INST` element type, collapsing `List<E>[]`, `List<String>[]`, `List<Integer>[]`, and raw `List[]` to `"[Ljava/util/List;"` (and 2D variants to `"[[Ljava/util/List;"`).
3. **`null` argument mapping** — Both `Gen.poly_call` (`gen/expr.blood:880,884`) and `poly_arg_key` (`gen/expr.blood:866`) map `JT_NULL` to `"Ljava/lang/Void;"`, matching `(Void) null` and `Void`-typed variables while staying distinct from `(Object) null`.
4. **Unnamed `TY_VAR` fallback** — When `t.k == TY_VAR && t.name.is_empty()`, `poly_arg_key` returns `false` (leaving `o` unchanged after `05864c2`), and `Gen.poly_call` discards `part` and appends the erased descriptor `ad`.

## Suspected Edge Bugs & Follow-ups

1. **[Fixed in `05864c2`] Same-named type variables across distinct declarations collide (`gen/expr.blood:855-859, 895`)**
   - `poly_arg_key` keyed type variables only by `t.name` (`"T${t.name};"`), ignoring declaring symbol `t.r` and parameter index `t.ptr`.
   - Two distinct generic methods `<T> void m1(VarHandle, T)` and `<T> void m2(VarHandle, T)` and a class type parameter `class S<T>` with the same erased bound all collapsed into the single `g.drops` key `"set(TT;)V"`.
   - Fixed by keying on `"T${t.r.file}:${t.r.sym}:${t.ptr}:${t.name};"`.

2. **[Fixed in `05864c2`] Dropped-then-returned boolean `VarHandle.compareAndSet` order sensitivity (`gen/expr.blood:896-902`)**
   - When a returned call preceded a dropped call with the same `key`, `drops.insert(key, id_drop)` overwrote `id_ret`, producing 2 distinct `Methodref`s.
   - When a dropped call preceded a returned call with the same `key`, the dropped call left `id_drop` in `g.drops[key]`; the subsequent returned call saw `drops.lookup(key) is .Some(id_drop)` and reused `id_drop`, producing only 1 `Methodref`.
   - Fixed by appending a `:drop` / `:ret` mode suffix to `key`. (`g.dropped` is still not explicitly reset after `Gen.effect` returns.)

3. **[Fixed in `05864c2`] Lambda guard does not skip `J_PAREN` (`gen/expr.blood:897`)**
   - `Gen.effect` (`gen/expr.blood:190`) unwraps `J_PAREN`, so `g.up[id]` for a parenthesized call is `J_PAREN` rather than `J_LAMBDA`.
   - Fixed by walking past enclosing `J_PAREN` nodes before checking for `J_LAMBDA`.
   - Normal unparenthesized void expression lambdas `() -> vh.compareAndSet(...)` are refused with `"dropped result in a lambda"`; block lambdas `() -> { vh.compareAndSet(...); }` have parent `J_EXPR` and compile normally.

4. **[Fixed in `05864c2`] Dropped `MethodHandle.invokeExact` void-return specialization gap (`gen/stmt.blood:67`, `gen/lambda.blood:495`)**
   - `gen/stmt.blood:67` checked `a.c.tree.node(ks[0]).k == langserve.J_CALL` without `bare(...)`, and `gen/lambda.blood:495` called `g.effect` for void expression lambdas without setting `g.poly = JT_VOID`.
   - Fixed by unwrapping with `bare(...)` in `gen/stmt.blood`, setting `g.poly = langserve.JT_VOID` for void expression lambdas in `gen/lambda.blood`, and resetting `g.poly = langserve.JT_UNK` afterward in both sites.

5. **[Fixed in `05864c2`] Partial buffer mutation on `poly_arg_key` failure (`gen/expr.blood:860-863`)**
   - For an array wrapping an unnamed `TY_VAR` (e.g., `array(TY_VAR { name: "" })`), `poly_arg_key` previously appended `"["` before recursing and returning `false`.
   - Fixed by accumulating into a local `part = "["` and only pushing to `o` on `true`.

6. **`Gen.outside` and `Gen.head_spot` parenthesization interactions (`gen/expr.blood:376-381, 530-535`)**
   - Direct condition in `if (...)` with unparenthesized multiline generic call chain: `cx.toks[n.a - 1]` and `cx.toks[n.b]` match the `if (` and `)` tokens, so `Gen.outside` takes the paren branch (`at != n.a`) and emits the `if (` line for unboxing instead of delegating to `head_spot` (the `.orElse` line). Needs a JDK parity check when compilers are available.
   - Nested `((...))` wrapping a multiline generic call chain on the RHS of `&&`: `outside` sees `&&` before `n.a` and delegates to `head_spot`, which does not unwrap `J_PAREN` for a `J_CALL` child and returns `n.a` (the outer `(` line) rather than the `.orElse` line. Needs a JDK parity check when compilers are available.
   - Direct nested `((b))` inside `if (...)` walks outward to the `if (` line cleanly.
   - Unparenthesized multiline generic call chain on the RHS of `&&` stays on the `.orElse` line; non-generic `Boolean` call chain on the RHS of `&&` delegates to the receiver line via `head_spot`.

7. **[Fixed in `05864c2`] Minor key omission (`gen/expr.blood:895`)**
   - `key` previously omitted the method owner (`o`); fixed by prefixing `"$o:"`.
