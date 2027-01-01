# Parity Audit Cases (Batch B)

Disjoint second batch of small valid and invalid Java reproducers derived from the `java_const`, `java_syn`, `java_attr`, `java_fx`, and `classfile` audits.

> **Status:** Pure-authoring batch. These cases have **NOT** yet been executed against the JDK reference compiler or `redeye` (only corpus loading and `min_release` checks via `tools/parity.py`'s `load_cases` / `min_release` have been run).

## Cases

### 1. `java_const` (audit `ce2f776c` and related fixes)

| Case | Min release | Expected | Covers |
| --- | --- | --- | --- |
| `java8_small/ConstMinIntLong` | 8 | accept | `-2147483648`, `-9223372036854775808L`, `0xffffffff` / `0x80000000`, `0xffffffffffffffffL` / `0x8000000000000000L`, switch label `-2147483648` |
| `java8_codegen/ConstFloatNarrow` | 8 | accept | `NaN`, `±Infinity`, and out-of-range float/double casts to `int`/`long`/`byte`/`short`/`char` (constant-folded and runtime) |
| `java8_small/ConstShortCircuitDivZero` | 8 | accept | `true ? 1 : 1 / 0`, `false ? 1 / 0 : 2`, `false && (1 / 0 == 0)`, `true || (1 / 0 == 0)`, `true ? (byte) 3 : 1 / 0` |
| `java8_small/ConstSurrogateAndEscape` | 8 | accept | `"\ud800" + "\udc00"`, lone surrogates `"\ud800"` / `"\udc00"`, `'\ud800' + ""`, `"\u005c\n"` (2-char `\\n` per JLS §3.3), `"\u005cn"` (1-char LF) |
| `neg_syntax/StandaloneIntMin` | — | reject (line 2) | Standalone `2147483648` without unary `-` |
| `neg_syntax/StandaloneLongMin` | — | reject (line 2) | Standalone `9223372036854775808L` without unary `-` |
| `neg_syntax/EmptyHexLong` | — | reject (line 2) | `0xL` empty hex long literal |
| `neg_syntax/HexFloatNoExp` | — | reject (line 2) | `0x1p` hex float literal missing exponent digits |
| `neg_syntax/HexFloatTwoDots` | — | reject (line 2) | `0x1.2.3p0` hex float literal with multiple dots |
| `neg_types/FinalByteOverflow` | — | reject (line 2) | `static final byte B = 200;` out-of-range assignment |

### 2. `java_syn` (fixes `9255f5f9`: BUG-04, 07, 09, 10, 12)

| Case | Min release | Expected | Covers |
| --- | --- | --- | --- |
| `java14/YieldLabelCompound` | 14 | accept | `yield:` label + `break yield;`, compound assignments on `yield`, and `yield` in switch expression |
| `java16/QualifiedGenericInstanceof` | 16 | accept | `o instanceof Outer<String>.Inner<Integer, Long> x` (checked narrowing) and `o instanceof Outer<?>.Inner<?, ?> x` |
| `java8_types/AnnotatedTrailingArrayDims` | 8 | accept | `int a @A []`, `int b @A [];`, `int c[] @A []`, multi-decl `int d = 7, e @A []`, enhanced-for `for (int row @A [] : grid)` |
| `neg_syntax/QualifiedAnnotatedMref` | — | reject (line 22) | `Outer.@A Inner::new` (static nested) and `Outer.@A Sub::new` (inner class in instance method); javac 8–25 rejects with `<identifier> expected` |
| `java8_small/ExtendsPermitsPkg` | 8 | accept | Multi-file `class A extends permits.B` with `package permits;` |
| `neg_syntax/AnnotatedClassLiteral` | — | reject (line 12) | `Outer.@A Inner.class` (annotations are illegal on class literals per JLS §9.7.4 / §15.8.2) |
| `neg_modern/SealedPermitsSemicolon` | — | reject (line 1) | `sealed class A permits B; class C {}` (missing body / invalid terminator) |

### 3. `java_attr` (audit `35387397`: H4–H9)

| Case | Min release | Expected | Covers |
| --- | --- | --- | --- |
| `java21/SwitchGuardNestedExpr` | 21 | accept | Switch expression with `when` guard containing a nested `switch` expression (H4) |
| `java14/CondMixedPolyArms` | 14 | accept | Reference conditionals mixing `int`/`boolean`, `null`/`int`, `null`/`boolean`, and nested `switch` expression (H5) |
| `java8_lambda/SigPolyVoidLambda` | 8 | accept | Void-compatible expression lambda wrapping `MethodHandle.invokeExact()` (H6) |
| `neg_types/UnboundVarargsMrefZeroArg` | — | reject (line 8) | Unbound varargs method reference `A::m` targeting zero-arg `Supplier<Object>` (H7) |
| `java8_lambda/ArrayCloneMethodRef` | 8 | accept | Unbound `int[]::clone` and bound `src::clone` method references (H8) |
| `java16/VarargsRecordCtorRef` | 16 | accept | Varargs record `R::new` with 0-arg, 1-arg, 2-arg, and array targets (H9) |

### 4. `java_fx` (fixes `2837da7f`)

| Case | Min release | Expected | Covers |
| --- | --- | --- | --- |
| `java8_small/LabeledBreakInFinally` | 8 | accept | `L: { break L; }` inside `finally` preserving pending `try` exception, alongside outer-label break swallowing |
| `java8_small/PreciseRethrowClean` | 8 | accept | Precise rethrow with empty `try`, shadowed `catch`, and reassigned `catch` parameter |

### 5. `classfile` (fixes `953c3f3`, `bc385d0`)

| Case | Min release | Expected | Covers |
| --- | --- | --- | --- |
| `java8_small/SignedZeroBits` | 8 | accept | `-0.0` vs `+0.0` float/double constants, locals, division sign, boxed equality, and `floatToRawIntBits` / `doubleToRawLongBits` |
| `java8_codegen/DeepTryCatch` | 8 | accept | 10-level deeply nested valid `try`/`catch`/`finally` handlers |
| `java8_codegen/BoundarySwitch` | 8 | accept | Boundary `tableswitch`/`lookupswitch` span thresholds (`5*n - 10` vs `5*n - 9`), `Integer.MIN_VALUE`/`Integer.MAX_VALUE` span, empty/single/default switches |

## Notes

- All filenames are disjoint from the first audit batch commit `1459a866`.
- `Outer.@A Inner.class` is placed under `neg_syntax/` rather than a valid group because JLS §15.8.2 (`ClassLiteral: TypeName { [ ] } . class`) and §9.7.4 disallow type annotations in class literals.
- `QualifiedGenericInstanceof` uses a `Base<A, B, C>` supertype extended by `Outer<A>.Inner<B, C>` so the concrete narrowing cast `Base<String, Integer, Long>` to `Outer<String>.Inner<Integer, Long>` is checked rather than unchecked per JLS §5.1.6.2, alongside an unbounded wildcard test `Outer<?>.Inner<?, ?>`.
- `ConstSurrogateAndEscape` tests both `"\u005c\n"` (translates to `\\n`, length 2) and `"\u005cn"` (translates to `\n`, length 1) because `\u005c` is substituted during lexical translation (JLS §3.3) before escape sequence interpretation.
- `SigPolyVoidLambda` uses a custom `ThrowingRunnable` functional interface declaring `throws Throwable` because `MethodHandle.invokeExact` throws `Throwable`.
