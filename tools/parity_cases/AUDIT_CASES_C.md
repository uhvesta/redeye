# Parity Audit Cases (Batch C)

Disjoint third batch of small valid and invalid Java reproducers derived from the `gen/expr`, `java_ex`, `java_ty`, and `java_decl` audits and fixes. None of the filenames overlap Batch A (`1459a866`, `AUDIT_CASES.md`) or Batch B (`b639534b`, `AUDIT_CASES_B.md`).

> **Status:** Pure-authoring batch. These cases have **NOT** yet been executed against the JDK reference compiler or `redeye` (only corpus loading, duplicate-ID checking, and `min_release` checks via `tools/parity.py`'s `load_cases` / `min_release` have been run).

## Cases

### 1. `gen/expr` (audit `ac3148e`)

| Case | Min release | Expected | Covers |
| --- | --- | --- | --- |
| `java8_codegen/CondNarrowConst` | 8 | accept | H-1: `(byte) (c ? 300 : 20)` -> `44`, `(short) (c ? 40000 : 0)` -> `-25536`, `(char) (c ? (byte) -1 : 0)` -> `65535`, and `static final int X = 300; (byte) (c ? X : 0)` -> `44` (JLS §5.1.3, §5.5; JVMS §2.11.4) |
| `java14/SwitchNarrowConst` | 14 | accept | H-1: narrowing casts of `switch` expression constant arms to `byte`, `short`, and `char`, including field-constant arm `X` |
| `java8_codegen/InvokeExactVoidDiscard` | 8 | accept | H-2: discarded statement-expression `MethodHandle.invokeExact()` and `invokeExact(int)` targeting `void` method handles (must emit `()V` / `(I)V`, not `()Ljava/lang/Object;` + `pop`; JLS §15.12.3) |
| `java8_types/ErasureNarrowCheckcast` | 8 | accept | H-3: `CharSequence cs = ls.get(0);` on polluted `List<String>` holding a `StringBuilder` must emit `checkcast java/lang/String` and throw `ClassCastException`, while valid `String` succeeds (JLS §4.6, §5.2; JVMS §6.5) |
| `java8_codegen/ByteToShortWiden` | 8 | accept | M-5: `byte -> short` widening conversion in return and assignment positions (JLS §5.1.2; JVMS §2.11.4) |

### 2. `java_ex` (audit `fd21c165`)

| Case | Min release | Expected | Covers |
| --- | --- | --- | --- |
| `java8_types/BoxedConstFromByte` | 8 | accept | H-8 correction: `Short s = (byte) 1;` is valid per JLS §5.2 — constant expressions of type `byte`, `short`, `char`, or `int` may convert to `Byte`, `Short`, or `Character` when representable (moved from `neg_types/BoxedNarrowFromByte`) |
| `neg_types/NonConstFinalNarrow` | — | reject (line 4) | H-8: `final int runtime = hashCode(); byte b = runtime;` — non-constant `final` local cannot narrow implicitly to `byte` (JLS §4.12.4, §5.2, §15.28) |
| `neg_types/NonFinalFieldNarrow` | — | reject (line 5) | H-8: `int field = 1; byte b = field;` — non-final field cannot narrow implicitly to `byte` (JLS §4.12.4, §15.28) |
| `java8_types/SuperWildcardCast` | 8 | accept | H-4: `(short) list.get(0)` on `List<? super Integer>` (`CAP#1 -> Short -> short`) and `(Integer) list.get(0)` on `List<? super String>`, plus `ClassCastException` on mismatch (JLS §5.1.10, §5.5) |
| `neg_types/SuperWildcardUnbox` | — | reject (line 5) | H-4: `int x = list.get(0);` on `List<? super Integer>` cannot unbox captured upper bound `Object` (JLS §5.1.8, §5.1.10) |
| `java8_types/IntersectionTypeCast` | 8 | accept | H-6 / H-7: valid narrowing cast from multi-bound `<T extends A & B>` to `C` (runtime success and `ClassCastException`), `(A & B) o` intersection cast, and conditional lub (JLS §4.9, §5.5, §15.16) |
| `neg_types/IntersectionOverrideMismatch` | — | reject (line 11) | H-6: `<T extends A & C> void m(T)` does not override `<T extends A & B> void m(T)` yet shares erasure `m(A)` (JLS §4.9, §8.4.4, §8.4.8.3) |
| `neg_types/MultiBoundTyVarBadCast` | — | reject (line 5) | H-7: casting `<T extends String & I>` to `Integer` must be rejected because `final` bound `String` is disjoint from `Integer` (JLS §4.4, §5.5) |

### 3. `java_ty` (fixes `3c6e3433`, `0ae390a5`)

| Case | Min release | Expected | Covers |
| --- | --- | --- | --- |
| `java8_types/TypeParamDollarAndComment` | 8 | accept | M-8: class and method type parameters named `$T`, `T$1`, `$U`, `U$1` with `/* ... */` and `//` comments inside `<...>` (JLS §3.6–§3.8, §4.4) |

### 4. `java_decl` (fixes `1b4ec11d`, `b5fcc4fa`)

| Case | Min release | Expected | Covers |
| --- | --- | --- | --- |
| `neg_names/MemberShadowsEnclosingType` | — | reject (line 2) | DECL-02: member type with the same simple name as its enclosing class (JLS §8.1) |
| `neg_access/ClassExtendsRecord` | — | reject (line 1) | DECL-03: class directly extending `java.lang.Record` (JLS §8.1.4) |
| `neg_syntax/MultipleSuperclasses` | — | reject (line 4) | DECL-03: class `extends` clause naming two superclasses (JLS §8.1.4) |
| `neg_access/InterfaceImplementsClause` | — | reject (line 1) | DECL-03: interface declaring an `implements` clause (JLS §9.1.3) |
| `neg_types/OverrideIncompatibleTyVarReturn` | — | reject (line 7) | DECL-08: subclass overriding `T get()` with `String get()` (JLS §8.4.5) |
| `neg_exceptions/OverrideTyVarThrows` | — | reject (line 9) | DECL-09: override declaring checked `throws E` (`E extends IOException`) when superclass method throws nothing (JLS §8.4.6) |
| `neg_exceptions/OverrideSuperTyVarThrows` | — | reject (line 10) | DECL-09: override declaring `throws SQLException` when supertype declares `throws E` (`E extends IOException`) (JLS §8.4.6) |
| `neg_types/StaticHideIncompatibleReturn` | — | reject (line 9) | DECL-09: `static` method hiding superclass `static` method with incompatible return type (`int` vs `String`; note covariant narrowing is allowed by JLS §8.4.5 / §8.4.8.3) |
| `neg_exceptions/StaticHideWiderThrows` | — | reject (line 9) | DECL-09: `static` method hiding superclass `static` method with wider checked `throws IOException` (JLS §8.4.8.3) |
| `neg_modern/RecordVarComponent` | — | reject (line 1) | DECL-11: `record` component declared with `var` (JLS §8.10.1) |
| `neg_modern/RecordCStyleArrayComponent` | — | reject (line 1) | DECL-11: `record` component declared with C-style array brackets `int x[]` (JLS §8.10.1) |
| `neg_modern/RecordCanonicalRawMismatch` | — | reject (line 4) | DECL-11: canonical constructor parameter type raw `List` mismatching parameterized record component `List<String>` (JLS §8.10.4.1) |
