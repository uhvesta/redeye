# Implementation Design: Remaining Record-Pattern & Joined-Switch Refusals

- **Branch**: `fix/3d-refusal-pattern-try-design`
- **Base commit**: `85c0abd` (`fix/3d-refusal-record-pattern`)
- **Status**: Pure design doc — no production `*.blood` changes, no builds or tools executed.
- **Sources**: Repository code on `85c0abd`, JLS (6.3, 8.10.3, 14.11.3, 14.20.2, 14.20.3, 14.30), and JVMS (§4.10.1.6, §4.10.2.4, §4.7.3).

This doc specifies the minimal, verifier-safe implementation plan for the three remaining refusal sites left after `85c0abd`:

| # | Site (on `85c0abd`) | Message | Primary Files | Core Risk |
|---|---|---|---|---|
| 1 | `gen/pattern.blood:480` | `"record pattern outside a method body"` | `gen/gen.blood`, `gen/pattern.blood` | `rec_calls` / `rec_try` not scoped around `Gen.inits`; handler slot leak; non-zero stack before `OP_PUTFIELD` / `OP_PUTSTATIC`; `last_place` returning `NONE`. |
| 2 | `gen/pattern.blood:487` | `"record pattern in a try"` | `gen/flow.blood`, `gen/pattern.blood` | Duplicated `finally` copies share outer `rec_calls` (`.HandlerLocals` and wrong catch nesting); TWR resource initializers escape unwrapped into outer `try` or prior resource's suppression handler. |
| 3 | `gen/join.blood:193` *(line `181` pre-`85c0abd`)* | `"patterns of the same record"` | `gen/join.blood` | Enclosing hoist already bound every pattern node to distinct slots; re-binding duplicates slots/LVT; sharing away a pattern with type annotations drops/duplicates `CodeMark`s (`gen/anno.blood:485-486`). |

> **Line-number note on Site 3**: Commit `85c0abd` added `nested_uses_hash` (+12 lines) and removed 1 line from `Gen.runs` (+11 net). The `if g.hoisted { g.no(cx, n, "patterns of the same record"); return }` guard moved from `gen/join.blood:181` (pre-`85c0abd`) to `gen/join.blood:193` (on `85c0abd`). Line `181` on `85c0abd` is `g.bind(mut q, cx, mut a, first)` inside `Gen.bind_joined`.

---

## Shared Bytecode & `MethodBuilder` Invariants

Every patch below relies on the following invariants verified against `classfile/method.blood`, `gen/pattern.blood`, and `gen/anno.blood`:

1. **Flush pending state before `save_state()`**: `MethodBuilder.save_state` (`classfile/method.blood:1419-1424`) documents *"Take `pc()` first."* `Gen.open_records` (`gen/pattern.blood:575-579`) currently calls `g.m.save_state()` without calling `let _ = g.m.pc()` first. Taking `pc()` ensures `s.pc` matches the exact instruction boundary where the guarded region begins and avoids stale `m.attn` / `line_due` state.
2. **Handler local consistency (JVMS §4.10.1.6)**: `MethodBuilder.entry_handler` (`classfile/method.blood:1769-1790`) requires `!m.alive` (line `1774`), resets the operand stack to `[v]` (lines `1781-1783`), and captures the handler frame from `state`. `MethodBuilder.check_handler` (`classfile/method.blood:1817-1859`) checks that every slot `s < f.n_locals` with `want != V_TOP` keeps type `want` throughout `[start, end)` (lines `1834-1858`). Newly declared slots after `save_state()` (`want == V_TOP` or `s >= f.n_locals`) are allowed to transition freely.
3. **Handler temp slot cleanup**: `Gen.close_records` (`gen/pattern.blood:560`) allocates `s = g.m.new_local(v)` inside the `MatchException` handler and does **not** call `g.m.end_scopes(s)`. Every caller of `open_records()` / `close_records()` that is followed by more code in the same method **must** capture `first = g.m.next_local()` before `open_records()` and call `g.m.end_scopes(first)` after `close_records()`, matching `Gen.guarded_block` (`gen/pattern.blood:535,540`).
4. **Unstored slots emit no LVT entries**: `MethodBuilder.change_local` (`classfile/method.blood:582-593`) and `close_range` (`classfile/method.blood:595-607`) only push a `LocalRange` when `seen[slot]` transitions from `V_TOP` to a value and back to `V_TOP` with `pc > x.since`. An allocated slot that is never stored emits no `LocalVariableTable` entry.
5. **Type annotations key `LocalRange` by name CP index**: `Gen.put_code_marks` (`gen/anno.blood:482-489`) matches `g.m.ranges` by `r.name == g.tas[next].local`. If a `J_PAT` slot is never stored (`n == 0u32`), its `CodeMark` is silently dropped; if another variable shares the same name CP index, it gets attached to the wrong range or duplicated.
6. **`last_place` `NONE` safety**: `Gen.close_records` (`gen/pattern.blood:550-553`) initializes `at = langserve.NONE`, calls `g.last_place(...)`, then unconditionally calls `g.line(cx, at)`. `Gen.line` (`gen/gen.blood:226-229`) indexes `cx.toks[tok.to_u64()]` without bounds-checking `NONE`.
7. **Nesting & `rec_try` preservation**: `Gen.guarded_block` (`gen/pattern.blood:532-543`) saves and restores `(g.rec_calls, g.rec_try)` and restores `g.rec_try = inside` at line `537`. Thus `guarded_block` only emits `MatchException` handlers when its enclosing context already set `g.rec_try = true`.

---

## 1. `gen/pattern.blood:480` — `"record pattern outside a method body"`

### Current Behavior on `85c0abd`

`Gen.call_part` (`gen/pattern.blood:478-480`) refuses when `!g.rec_try`. `g.rec_try` is initialized to `false` (`gen/gen.blood:164`), set to `true` only by `Gen.open_records` (`gen/pattern.blood:577`), and reset to `false` by `Gen.close_records` (`gen/pattern.blood:547`).

Call sites of `open_records()` / `close_records()` on `85c0abd`:
- `Gen.method` (`gen/gen.blood:872, 876, 887`): wraps normal method bodies, `this(...)` constructors (`how == 2u8`), and post-`super(...)` constructor bodies (`how == 1u8`, after `g.inits` at line `876`).
- `Gen.lambda` (`gen/lambda.blood:474, 476, 486, 487, 494`): wraps block and expression lambdas.
- `Gen.guarded_block` (`gen/pattern.blood:536, 539`): wraps `try` bodies, but preserves outer `g.rec_try` (line `537`).

Contexts where `g.rec_try` is `false` today:
1. **Default constructor initializers** (`gen/gen.blood:864`): `body is .None` calls `g.inits(mut q, cx, mut a, ks, false)` with no `open_records()`.
2. **Constructor initializers before body** (`gen/gen.blood:869`, `how == 0u8`): `g.inits(mut q, cx, mut a, ks, false)` runs **before** `let state = g.open_records()` at line `872`.
3. **Constructor initializers after explicit `super(...)`** (`gen/gen.blood:876`, `how == 1u8`): `g.inits(mut q, cx, mut a, ks, false)` runs **before** `state = g.open_records()`.
4. **Static initializers `<clinit>`** (`gen/gen.blood:947-967`): `Gen.clinit` calls `g.enum_init` (`:960`) and `g.inits(mut q, cx, mut a, ks, true)` (`:961`) with no `open_records()`.
5. **`try` inside a `J_INIT` block**: because `guarded_block` preserves `inside` (`gen/pattern.blood:537`), even a record pattern inside a `try { ... }` inside a static or instance initializer block hits line `480`.

**Note on record compact constructors**: For a record compact constructor (`compact == true`), `ctor_call_at` returns `how == 0u8` (`gen/gen.blood:867`). So `open_records()` (`gen/gen.blood:872`) and `close_records()` (`gen/gen.blood:887`) **already** wrap the compact constructor body and `g.comp_inits(mut q)` (`gen/gen.blood:879`). Records cannot have instance fields or instance initializer blocks (JLS 8.10.3), so only **static** fields/init blocks on records (via `<clinit>`) hit line `480`.

### Invariants for Initializers (`Gen.inits`)

- **Per-initializer scoping**: Wrapping each `J_INIT` block (`gen/gen.blood:619`) and each `J_FIELDS` initializer (`gen/gen.blood:639`) individually — rather than wrapping the entire `Gen.inits` loop — matches `javac`'s handler placement and avoids one handler spanning multiple fields with different `last_place` line numbers.
- **Stack depth 0 on `J_FIELDS`**: For instance fields (`!is_static`), `gen/gen.blood:637` pushes `aload_0` (`this`) before calling `g.expr` at line `639`. Starting `open_records()` **before** `if !is_static { g.m.load(0u32) }` (line `637`) and calling `close_records(...)` **after** `OP_PUTFIELD` / `OP_PUTSTATIC` (line `643`) guarantees operand stack depth `0` at both `save_state()` and the `OP_GOTO` / `land_here(out)` in `close_records`. `g.rec_calls` still records only the exact `[from, to)` PCs of `invokevirtual` accessor calls (`gen/pattern.blood:496-501`), excluding `aload_0` and `putfield`/`putstatic`.
- **Initialized `this`**: `super_init` always runs before `g.inits` (`gen/gen.blood:864, 869, 876`), so slot `0` is already initialized `LMyClass;` (not `V_UNINIT_THIS`).
- **LVT & slot scoping**: Saving `first = g.m.next_local()` before `open_records()` and calling `g.m.end_scopes(first)` after `close_records()` prevents the `MatchException` handler's caught `Throwable` slot `s` from leaking into later initializers or constructor body statements.
- **No cross-constructor interference**: `Gen.method` begins a fresh `MethodBuilder` per constructor (`gen/gen.blood:843`), and `open_records()` / `close_records()` clear `g.rec_calls` and restore `g.rec_try`. On `NeedsWideJumps` retries (`gen/gen.blood:841-899, 955-965`), each retry re-executes cleanly.
- **`LineNumberTable`**: For `J_INIT`, `last_place` scans the `J_INIT` node `k` (or each statement `b`; scanning `k` handles patterns across all statements inside the block). For `J_FIELDS`, `last_place` scans `init_id = a.c.tree.kid(v, 0)`. In both cases, `at` must be checked against `langserve.NONE` before `g.line(cx, at)`.
- **Nested `try` inside `J_INIT` / `J_FIELDS`**: Once `open_records()` sets `g.rec_try = true` for the initializer, any nested `try` body calls `guarded_block`, which sees `inside == true` and saves/restores `(g.rec_calls, g.rec_try)` cleanly.

### Minimal Patch Plan (Site 1)

1. **`gen/pattern.blood:575-579` (`Gen.open_records`)**:
   - Add `let _ = g.m.pc()` immediately before `g.m.save_state()`.
2. **`gen/pattern.blood:551-553` (`Gen.close_records`)**:
   - Guard `if at == langserve.NONE { g.no(cx, a.c.tree.node(body), "record pattern line not certain"); return }` before `g.line(cx, at)`.
3. **`gen/pattern.blood` (optional small helper `Gen.open_rec_scope` / or inline in `Gen.inits`)**:
   - In `Gen.inits` (`gen/gen.blood:609-648`):
     - For `J_INIT` (`gen/gen.blood:619`): if `!g.has_pats`, emit unchanged. Otherwise save `(calls, inside) = (g.rec_calls.clone(), g.rec_try)`, `first = g.m.next_local()`, `state = g.open_records()`, emit `for b in kids(a, c) { g.stmt(...) }`, call `g.close_records(mut q, cx, mut a, k, state)`, `g.m.end_scopes(first)`, restore `g.rec_calls = calls; g.rec_try = inside` (also preserve `g.phase = 0u32`).
     - For `J_FIELDS` (`gen/gen.blood:637-644`): if `!g.has_pats`, emit unchanged. Otherwise take `init_id = a.c.tree.kid(v, 0)`, save `(calls, inside)`, `first = g.m.next_local()`, `state = g.open_records()`, emit `aload_0` (if `!is_static`), `g.expr(..., init_id, t)`, `g.member`, `putfield`/`putstatic`, then `g.close_records(mut q, cx, mut a, init_id, state)`, `g.m.end_scopes(first)`, restore `(g.rec_calls, g.rec_try)`.
     - Check `if !g.why.is_empty() { return }` after `g.expr` so `close_records` is not run after a refusal.
   - Alternative shortcut: avoid opening a record scope on initializers where `!has_kind(a, k, langserve.J_RECPAT, langserve.J_RECPAT, false)` (or `init_id`) — zero bytecode/snapshot overhead for non-record-pattern initializers.
4. **Reset safety in `Gen.method` / `Gen.clinit`**:
   - Ensure `g.rec_calls.clear(); g.rec_try = false` at method start (or immediately after `g.m.begin(...)` at `gen/gen.blood:843, 956`), defensive against future early-return paths.

### Fail-Safes Where Refusal Must Remain (Site 1)

- **Enum constant constructor arguments (`Gen.enum_init`, `gen/class.blood:550`)**: `g.args(...)` executes inside `<clinit>` while `NEW`, `DUP`, `LDC name`, and `ICONST ordinal` are on the operand stack (depth 4). Keep `g.rec_try == false` during `enum_init` until/unless enum args are wrapped with stack-safe temp handling or a `new`..`putstatic` depth-0 handler.
- **Pre-`super(...)` statements and `super(...)` arguments (`gen/gen.blood:872-876`, `how == 1u8`, `i <= call_at`)**: Slot `0` holds `V_UNINIT_THIS` and `state` is `0u32` with `g.rec_try == false`. Keep refused at `gen/pattern.blood:480` until flexible-constructor-body handler verification is explicitly validated.
- **`last_place` returning `langserve.NONE`**: Refuse instead of indexing `cx.toks[NONE]`.
- **Annotated locals in `IN_SHARED` init blocks**: Existing refusal at `gen/anno.blood:421` remains unchanged.
- **Hidden temps in lambdas with `-g`**: Existing refusal at `gen/debug.blood:124` remains unchanged.

---

## 2. `gen/pattern.blood:487` — `"record pattern in a try"`

### Current Guard on `85c0abd`

`gen/pattern.blood:481-491` walks `g.up` until `J_LAMBDA | J_METHOD | J_BODY | J_CLASS` and refuses at line `487` if `un.k == langserve.J_TRY` and any of three disjuncts holds:
1. `a.c.tree.node(was).k == langserve.J_LOCAL` — TWR resource variable initializer (`try (R r = expr) { ... }`).
2. `un.x >> 16 != 0u32 && was != a.c.tree.kid(un, (un.x >> 16).to_u64()) && a.c.tree.node(was).k != langserve.J_CATCH` — TWR expression resource (`try (expr) { ... }`). (Also matches the `finally` kid when `res > 0`.)
3. `un.f & langserve.JF_BODY != 0u8 && a.c.tree.kid(un, un.n.to_u64() - 1) == was` — `finally` block.

### Part A: `finally` Duplicated Exit Paths

`Gen.try_` emits the `finally` block (`e.last` / `last`) in **three** distinct places:
1. **`Gen.run_last` (`gen/flow.blood:17`)**, called on every non-exceptional exit path:
   - `Gen.after_part` (`gen/flow.blood:148`), invoked after the `try` body (`:84`) and after each non-final `catch` (`:110`).
   - `Gen.stmt` `J_RETURN` (`gen/stmt.blood:107`), after storing return value into `kept` (`:105`).
   - `Gen.jump_out` (`gen/stmt.blood:170`), for `break` / `continue` exiting the `try` / `catch`.
   - `Gen.go_out` (`gen/switch.blood:488`), for `yield` exiting the `try` / `catch`.
2. **Rethrow handler in `Gen.try_` (`gen/flow.blood:130`)**, after `new_reg_segment()` (`:118`), `entry_handler` (`:122`), and storing caught `Throwable` into `s` (`:124`).
3. **Empty-`try` shortcut in `Gen.try_` (`gen/flow.blood:81`)**, when `start == end && res == 0 && g.m.is_alive()`.

**Why lifting `:487` alone is broken**:
- `g.rec_calls` is flat on `Gen` (`gen/gen.blood:145`). Without per-copy `guarded_block`, accessor PCs from every duplicated `finally` copy append to the enclosing `guarded_block` (or method).
- On a copy emitted inside the `try` body (`return` / `break` / `continue` / `yield`), `MatchException` would be handled by the `try`'s own `catch` clauses instead of escaping the `try` (violates JLS 14.20.2).
- On `gen/flow.blood:130` (rethrow), `gen/stmt.blood:107` (`kept` local), or `gen/flow.blood:110` (`catch` variable slot), local slot layouts differ from the enclosing `state` snapshot, causing `MethodBuilder.check_handler` (`classfile/method.blood:1836,1847`) to fail with `.HandlerLocals`.

**Invariants when using `g.guarded_block` for each `finally` copy**:
- **Exception-table gaps**: In `Gen.run_last` (`gen/flow.blood:9, 21-22`), `from = g.m.pc()` is recorded *before* `g.block(e.last)`, and callers call `end_gap` *after* the exit `OP_GOTO` / `OP_RETURN` (`gen/flow.blood:152`, `gen/stmt.blood:116`, `gen/stmt.blood:181`, `gen/switch.blood:493`). Replacing `g.block` at `:17` with `g.guarded_block` places both the duplicated `finally` code **and** its inline `MatchException` handler strictly inside the gap — so the `try`'s own handlers never cover either.
- **Abruptly completing `finally`**: If `finally` ends dead (`!g.m.is_alive()`), `close_records` sets `out = 0u32` (`gen/pattern.blood:549`), emits the handler ending in `athrow`, and leaves `m.alive == false`. `land_here(0u32)` is a no-op, and the caller skips the dead `OP_GOTO` / `OP_RETURN` while still closing the gap.
- **Rethrow path (`gen/flow.blood:126-135`)**: `stop = g.m.pc()` at `:126` is already taken *before* `finally`. Wrapping `:130` in `g.guarded_block(mut q, cx, mut a, last)` keeps `s` (`Throwable` temp) below `first = g.m.next_local()`, captures `state` with `s: Throwable`, and places the `MatchException` catch row at PCs `>= stop` — completely disjoint from the `s.1 == stop` catch rows registered at `:131`. `check_handler` at `:131` only scans changes with `pc < stop`, so it is unaffected.
- **Empty-`try` shortcut (`gen/flow.blood:81`)**: Runs with `g.exits` already truncated (`:80`) and stack depth 0; `g.guarded_block(mut q, cx, mut a, last)` emits a self-contained `MatchException` handler before returning.
- **Sequential `g.rec_slots` / `g.slots` reuse**: Each duplicated copy runs `g.bind` on the same AST node IDs sequentially, overwriting `g.rec_slots` / `g.slots`. Because `guarded_block` ends each copy's scopes with `g.m.end_scopes(first)` before the next copy starts, there is no slot conflict across copies.
- **`LineNumberTable`**: `close_records` runs `last_place` on `last`, producing the exact same handler line number on every copy. `after_part`'s `g.line(cx, last.b - 1u32)` (`gen/flow.blood:149`) executes after `close_records`'s `land_here(out)`.
- **Nested `run_last` / `g.exits`**: `run_last` pops exits `>= i` before invoking `guarded_block` and pushes them back afterward (`gen/flow.blood:7, 19`). `guarded_block` does not mutate `g.exits`.

### Part B: Try-with-Resources Resource Initializers

In `Gen.with_resource` (`gen/flow.blood:171-252`):
- Resource `i`'s initializer (`e` for `J_LOCAL` at `:191`, or `ks[i]` for expression resource at `:196`) is emitted **once**, at stack depth 0, **before** resource `i`'s own `[start, end)` (`start` is taken at `:202` after `g.m.store(slot)` at `:201`).
- However, `Gen.try_` (`gen/flow.blood:76`) calls `g.with_resource` directly (not via `guarded_block`), so:
  - Resource `0`'s initializer sits inside `try`'s own `catch` / `finally` `[start, end)` (`gen/flow.blood:71..77`) while its `rec_calls` would escape to the enclosing method (wrong exception type caught by `catch (Throwable)` / `catch (RuntimeException)` — violates JLS 14.20.3 + 14.11.3).
  - Resource `i > 0`'s initializer sits inside resource `0..i-1`'s `close()` suppression `[start, end)` (`:202..209`), so an unwrapped accessor exception would be passed to `addSuppressed` instead of `MatchException`.

**Invariants when wrapping each resource initializer**:
- Declare `slot` **first** (`gen/flow.blood:188` / `:197`, along with `g.mark_local` at `:189` or `g.secret` at `:198`).
- Capture `rec_first = g.m.next_local()` **after** `slot` is declared (so `end_scopes(rec_first)` keeps `slot` alive while freeing the handler's `Throwable` temp `s`).
- Save `(calls, inside) = (g.rec_calls.clone(), g.rec_try)`, call `state = g.open_records()` (with `let _ = g.m.pc()`), restore `g.rec_try = inside`.
- Emit `g.line(...)`, `g.expr(..., init_id, t)`, and `g.m.store(slot)` (line `201`) **before** `close_records`.
  - Stack depth at `close_records`'s `OP_GOTO` / `land_here(out)` is `0`.
  - `slot` transitions `V_TOP -> ResourceType` inside the guarded region; `check_handler` allows this because `want == V_TOP` in `state` (`classfile/method.blood:1836,1847`).
  - `g.rec_calls` covers only the `invokevirtual` accessor PCs inside `init_id`, not `store(slot)`.
- Call `g.close_records(mut q, cx, mut a, init_id, state)`, `g.m.end_scopes(rec_first)`, restore `g.rec_calls = calls; g.rec_try = inside` — all **before** `let start = g.m.pc()` at `:202`.
  - If resource `i`'s initializer throws in an accessor, `MatchException` is thrown *before* resource `i` is registered for auto-close (JLS 14.20.3.1), while still being inside resource `0..i-1`'s suppression region and any enclosing `try`'s `catch`/`finally`.
- Also covers `try (R r = ...) { ... }` with `catches == 0 && last == NONE` (`gen/flow.blood:67`).

### Minimal Patch Plan (Site 2)

1. **`gen/flow.blood:17` (`Gen.run_last`)**: change `g.block(mut q, cx, mut a, a.c.tree.node(e.last))` → `g.guarded_block(mut q, cx, mut a, e.last)`.
2. **`gen/flow.blood:81` (`Gen.try_` empty-`try` shortcut)**: change `g.block(mut q, cx, mut a, a.c.tree.node(last))` → `g.guarded_block(mut q, cx, mut a, last)`.
3. **`gen/flow.blood:130` (`Gen.try_` rethrow handler)**: change `g.block(mut q, cx, mut a, ln)` → `g.guarded_block(mut q, cx, mut a, last)`.
4. **`gen/flow.blood:180-201` (`Gen.with_resource`)**: wrap `g.expr(..., init_id, t)` + `g.m.store(slot)` with the per-initializer record scope above (only when `g.has_pats` and `g.rec_try`), returning early if `!g.why.is_empty()`.
5. **`gen/pattern.blood:481-491` (`Gen.call_part`)**: remove the `if k == langserve.J_TRY && (...)` refusal at line `487` **only after** steps 1–4 (and `gen/pattern.blood:553,578` from Site 1) are in place. Keep the `while` loop break conditions at line `488`.

> **Related observation (out of scope for `:487`)**: `J_CATCH` bodies at `gen/flow.blood:107` use `g.block` instead of `g.guarded_block`. Line `:487` does not refuse `J_CATCH` today; wrapping `:107` in `g.guarded_block` is worth checking separately for cases like `try { try { } catch (E e) { if (o instanceof P(int x)) ... } } catch (Throwable t) { ... }` where the outer `catch` should see `MatchException` rather than the raw accessor exception.

### Fail-Safes Where Refusal Must Remain (Site 2)

- **Non-empty operand stack in `Gen.go_out` (`gen/switch.blood:309, 485-494`)**: `gen/switch.blood:309` only spills the enclosing operand stack to `kept` when `kids_have(a, n, J_TRY, J_SYNC)`. If an inner `switch` expression *without* a `J_TRY` is evaluated inside an expression inside an outer `try { ... } finally { ... }` (e.g., `try { int z = 1 + switch (k) { default -> { yield 2; } }; } finally { if (o instanceof P(int x)) ... }`), `g.m.stack_depth()` is non-zero when `go_out` calls `run_last` (`gen/switch.blood:488`). Keep a refusal in `Gen.run_last` (or in `call_part`) if `e.last != NONE && g.m.stack_depth() > 0u32 && g.has_pats` until `go_out` guarantees stack depth 0.
- **`g.rec_try == false`**: If Site 2 is landed without Site 1, keep `gen/pattern.blood:480` active so `finally` / TWR initializers inside `<clinit>` or field initializers remain refused.
- **`last_place` returning `langserve.NONE`**: Handled by the Site 1 guard at `gen/pattern.blood:551-553`.
- **Nested `J_LAMBDA` / `J_CLASS` / `J_BODY`**: Already separate `Code` attributes; loop breaks at `gen/pattern.blood:488`.

---

## 3. `gen/join.blood:193` *(line `181` pre-`85c0abd`)* — `"patterns of the same record"` when `g.hoisted == true`

### All Callers Where `g.hoisted == true`

`g.hoisted` is set to `true` in exactly **five** places (and reset to `false` on entering any `J_BLOCK` at `gen/stmt.blood:15-18`):

| # | Site | What Already Bound |
|---|---|---|
| 1 | `gen/expr.blood:238` (`Gen.hoist`, `gen/pattern.blood:199-207`) | `binds(a, id)` walked `id` up to `J_BLOCK` / `J_LAMBDA` / `J_CLASS` / `J_BODY`, binding every `J_RECPAT` / `J_PAT` in **reverse order** (`gen/pattern.blood:204`). |
| 2 | `gen/pattern.blood:234` (`Gen.hoisted_stmt`, `gen/pattern.blood:210-240`) | `binds(a, id)` walked the `if` / `while` / `do` / `for` up to `J_BLOCK` / etc., binding `seen` in `g.placed` and the rest at line `233`. *(Note: `J_SWITCH` itself is in `around` at `:212` and never sets `g.hoisted = true`.)* |
| 3 | `gen/switch.blood:356` (outer open `switch`, after `case_head` at `:354`) | `case_head` (`gen/pattern.blood:731-734`) ran `binds(a, outer_case)` (only when `!g.hoisted`), binding all unblocked patterns inside the outer case including any inner joined `switch`. |
| 4 | `gen/join.blood:272` (outer joined `switch` body in `Gen.ask_part`) | `case_inner_binds(a, outer_case)` (`gen/join.blood:266-268`) bound all unblocked patterns in the outer case's `when` guard and body, including any inner joined `switch`. |
| 5 | `gen/join.blood:309` (outer joined `switch` `when` guard in `Gen.or_on`) | Same `case_inner_binds` (`:266-268`) or `case_head` (`:731-734`) already ran before `or_on`. |

In **all five** cases, when `Gen.join_cases` (`gen/join.blood:190`) is entered with `g.hoisted == true`, every non-unnamed `J_RECPAT` and `J_PAT` in the joined `cs` (their labels, `when` guards, and unblocked bodies) **already has its own distinct slot** in `g.rec_slots` / `g.slots`!

### Interaction with `gen/switch.blood:340` and `gen/switch.blood:378`

- **`gen/switch.blood:340`** (`"end of joined cases"`): Checks `plain_end` on the last case of an open `switch` when `spot != langserve.NONE`. Arrow cases (and `switch` expressions) always pass `plain_end` (`gen/join.blood:111`); non-plain colon-switch last cases remain refused safely.
- **`gen/switch.blood:378`** (`"switch expression that runs out"`): Fires for `X_TEST` (boolean-condition `switch` expressions — the exact context of callers 1, 2, and 5 where `g.hoisted == true`!) if fallthrough leaves `g.m.is_alive() == true` after all cases. Note that `switch_on` captures its own `first = g.m.next_local()` (`gen/switch.blood:240`) and calls `g.m.end_scopes(first)` at `:377`, so inner switch temporaries (`ask.subject`, `ask.from`, `ask_part` locals) are cleaned up without touching the outer hoisted pattern slots.

### Invariants When Reusing Hoisted Slots

- **Lifetime**: The outer hoist allocated every pattern's slot before entering the inner `switch`, and calls `end_scopes` only after the outer construct finishes. Reusing `first`'s hoisted slot for all duplicate patterns in the same `runs` group is valid across the entire inner `switch` and each case body.
- **Type match**: `Gen.runs` (`gen/join.blood:133`) merges consecutive cases into a run only when `pt == last && at == slot && nth == part`, so `first`'s slot verification type matches every shared `p` in the run.
- **LVT**: Slots originally allocated by the outer hoist for the shared-away duplicate `cs[j]` patterns are never stored, so `MethodBuilder.change_local` / `close_range` (`classfile/method.blood:582-607`) emit **no** `LocalRange` / LVT entry for them. Only `first`'s slot appears in `LocalVariableTable`.
- **`CodeMark` / type annotations hazard**: If a shared-away `J_PAT` (`p != first`) had a type annotation, `Gen.bind` already called `g.mark_local` (`gen/pattern.blood:177` → `gen/anno.blood:423`), pushing a `CodeMark` to `g.tas`. In `put_code_marks` (`gen/anno.blood:485-486`), that `CodeMark` will be silently dropped (unique name, `n == 0`) or duplicated/misattached (same name). Refuse in this case.
- **Capture renaming**: `Gen.share` (`gen/join.blood:173`) still runs `nested_uses_hash` whenever `local_name(cx, l) != local_name(cx, m)`, preserving the `85c0abd` guard.
- **Silent lookup hazards**:
  - `gen/join.blood:212` currently does `g.m.load(g.rec_slots.lookup(ts[i].0) ?? 0u32)` — a silent fallback to `this` (slot `0`) on a miss. Validate `!= NONE` before loading.
  - `gen/join.blood:170` calls `local_at(cx, n.t)` and indexes `cx.locals[l.to_u64()]` at `:173` without checking `l == NONE || m == NONE` or unnamed patterns. Guard both.

### Minimal Patch Plan (Site 3 — Option A, ~15–20 lines in `gen/join.blood`)

1. **Add `Gen.share_joined`** mirroring `Gen.bind_joined` (`gen/join.blood:177-187`), without calling `g.bind`:
   - For each run `r` in `g.runs(mut q, cx, mut a, cs, i)`:
     - Let `ts = tests_in(a, cs[r.0])` and `first = tested(a, ts[i])`.
     - If `!is_unnamed_part(cx, a.c.tree.node(first)) && !is_unnamed_pat(cx, a.c.tree.node(first))` and `g.pattern_slot(cx, a, first) == langserve.NONE`: refuse (`g.no(cx, a.c.tree.node(first), "patterns of the same record"); return`).
     - If `r.1 - r.0 > 1`:
       - For `j in r.0 + 1..r.1`, let `p = tested(a, tests_in(a, cs[j])[i])`. Refuse if `p` is a `J_PAT` with type annotations (`has_anno(cx, pn.a.to_u64(), pn.t.to_u64())`). Call `g.share(cx, a, cs[j], p, first)`.
       - Recurse `g.share_joined(mut q, cx, mut a, cs[r.0..r.1].to_vec(), i + 1)`.
     - Else: verify remaining `j in i + 1..ts.len()` (non-unnamed) already have `g.pattern_slot != NONE`.
2. **Update `Gen.join_cases` (`gen/join.blood:190-203`)**:
   - Replace line `193` with:
     - When `g.hoisted`: verify `g.pattern_slot(cx, a, e) != langserve.NONE`, refuse if any `label_of(a, cs[j])` (`j >= 1`) has type annotations on a `J_PAT`, call `g.share(cx, a, cs[j], label_of(a, cs[j]), e)` for `j in 1..cs.len()`, and call `g.share_joined(mut q, cx, mut a, cs, 0)`.
     - When `!g.hoisted`: keep the existing `g.bind(e)` / `g.share` / `g.bind_joined` sequence unchanged.
3. **Update `Gen.ask_part` (`gen/join.blood:266-268`)**:
   - Only call `g.bind(mut q, cx, mut a, v)` when `!g.hoisted`. When `g.hoisted`, verify non-unnamed `v` in `case_vs` already has `g.pattern_slot(cx, a, v) != langserve.NONE`.
   - At line `212`, replace `?? 0u32` with a fail-safe `g.no(cx, a.c.tree.node(ts[i].0), "record pattern slot not certain"); return` if missing.
4. **Harden `Gen.share` (`gen/join.blood:166-174`)**:
   - Return early for `is_unnamed_part` / `is_unnamed_pat`; check `slot == langserve.NONE || l == langserve.NONE || m == langserve.NONE` and refuse safely instead of indexing `cx.locals[NONE]`.

> **Option B (deferred, only if exact `Code.max_locals` parity is required)**: Under Option A, unused hoisted slots stay `V_TOP` (valid per JVMS and absent from LVT), but `Code.max_locals` can be higher than `javac`'s and hoisted slots are allocated in reverse order (`gen/pattern.blood:204`). Avoiding those dead allocations would require running `groups`/`runs` before `Gen.hoist` / `Gen.hoisted_stmt` / `Gen.case_head`, which pulls `langserve.Q` and `gen/join.blood` into `gen/pattern.blood:204,233,734`. Defer unless parity tests explicitly gate `Code.max_locals` on hoisted joined switches.

### Fail-Safes Where Refusal Must Remain (Site 3)

- Any shared-away `J_PAT` (`p != first`) carrying type annotations (`has_anno(cx, pn.a.to_u64(), pn.t.to_u64())`), per `gen/anno.blood:485-486`.
- Any missing hoisted slot (`langserve.NONE`) in `join_cases`, `share_joined`, `ask_part:212`, or `ask_part:268` when `g.hoisted`.
- Missing `local_at` or `slot` in `Gen.share`.
- Existing `gen/join.blood:173` (`"joined pattern variables of different names"` when `nested_uses_hash` is true).
- Existing `gen/switch.blood:340` (`"end of joined cases"`) and `gen/switch.blood:378` (`"switch expression that runs out"`).

---

## Recommended Rollout Order & Tests

1. **Patch 1 (Site 1 + shared guards)**: `gen/pattern.blood:551-553, 575-579` + `gen/gen.blood:609-648` (and defensive reset at `:843, 956`).
   - Tests in `gen/pattern_try_join_tests.blood`: flip `ptj_refuses_record_pattern_in_field_initializer` to expect `MatchException`; add instance init block, static field/init block (`<clinit>`), record static field/init block, default constructor with field initializer, `super(...)` ctor with field initializer, `try` inside static init block, and keep-refused test for enum constant arg.
2. **Patch 2 (Site 2)**: `gen/flow.blood:17, 81, 130, 180-201` + `gen/pattern.blood:487`.
   - Tests: flip `ptj_refuses_record_pattern_in_finally` and `ptj_refuses_record_pattern_in_twr_resource` to expect `MatchException`; add `finally` with `return`, `break`, `continue`, `yield`, empty `try`, throwing `try`, abrupt `finally`, multi-resource TWR (record pattern in resource 0 and resource 1 inside enclosing `try`/`catch`), and keep-refused test for `go_out` with non-zero outer operand stack.
3. **Patch 3 (Site 3)**: `gen/join.blood` (`share_joined`, `join_cases`, `ask_part:212,268`, `share`).
   - Tests: joined record-pattern `switch` in `&&` RHS, `if` condition, unblocked `if` branch, outer open `switch` case arm (no `{}`), outer joined `switch` case arm (no `{}`), outer joined `switch` `when` guard; plus keep-refused tests for type-annotated shared-away `J_PAT`, capturing lambda with renamed variable, non-plain colon end (`gen/switch.blood:340`), and falling-out `X_TEST` (`gen/switch.blood:378`).
4. **Deferred verification (outside pure-authoring)**: compile and run `javap -v` / JVM verifier checks (`-Xverify:all`) across all new cases, especially `StackMapTable`, `ExceptionTable`, `LocalVariableTable`, and `LineNumberTable` parity.
