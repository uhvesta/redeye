# Parity Audit Cases (Batch D)

Disjoint fourth batch of small valid and invalid Java reproducers covering **3C.2** (releases 8–16 switch code) and **3F.5** (extreme inputs). None of the filenames or stems overlap `work/merge`, Batch A (`1459a866`, `AUDIT_CASES.md`), Batch B (`b639534b`, `AUDIT_CASES_B.md`), Batch C (`a41679ca`, `AUDIT_CASES_C.md`), or the `extremes/` branches (`84a544d`, `86e7070`).

> **Status:** Pure-authoring batch. These cases have **NOT** yet been executed against the JDK reference compiler or `redeye` (only corpus loading, duplicate-ID checks, and `min_release` checks via `tools/parity.py`'s `load_cases` / `min_release` have been run).

## Cases

### 1. 3C.2 — Releases 8–16 switch code

| Case | Min release | Expected | Covers |
| --- | --- | --- | --- |
| `java8_codegen/EnumSwitchSameAndExt` | 8 | accept | Multi-file case (`ExtColor.java`, `EnumSwitchSameAndExt.java`): same-top-level nested enum switch (exercises pre-21 synthetic switch map vs 21+ direct ordinal switch), external enum switch map, `if (false)` dead branch not polluting switch map keys, empty enum switch, and `null` `NullPointerException` checks (JLS §14.11) |
| `java8_codegen/StringSwitchHashCollide` | 8 | accept | 4-way positive `String.hashCode()` collision (`AaFB`/`AaEa`/`BBFB`/`BBEa` = `2031868`), 2-way collision (`FB`/`Ea` = `2236`), 4-way negative collision (`k7zAaAa`/`k7zAaBB`/`k7zBBAa`/`k7zBBBB` = `-2132049330`) with `static final` constant concat, Greek BMP collision (`\u03b1B`/`\u03b2#` = `29361`), supplementary surrogate-pair collision (`\uD83D\uDE00`/`\uD83C\uDE1F` = `1772899`) with fallthrough, embedded-NUL collision (`\u00ff\u0000`/`\u00fe\u001f` = `7905`), and `null` NPE |
| `java8_codegen/SwitchLargeSparseLookup` | 8 | accept | Unsorted 32-key sparse `lookupswitch` spanning `Integer.MIN_VALUE` through `Integer.MAX_VALUE`, verifying sorted pair emission and `default` misses (JVMS §3.10) |
| `java8_codegen/SwitchDenseTable` | 8 | accept | Contiguous 36-case negative-to-positive `tableswitch` (`-10..25`) and 10-case gapped `tableswitch` (`100, 102, ..., 118`), verifying hole and out-of-range `default` jumps (JVMS §3.10) |
| `java8_codegen/SwitchFallthroughMix` | 8 | accept | Multi-step fallthrough with cross-case local declaration/reassignment, conditional `break`, and labeled outer loop `continue`/`break` inside `switch` (JLS §14.11, §16.2.9) |
| `java8_codegen/SwitchDefaultMiddle` | 8 | accept | `default:` placed first and in the middle of `case` labels, both with `break` and falling through into the following `case`, across `int`, `String`, and `enum` switches (JLS §14.11) |
| `java8_codegen/SwitchEmptyForms` | 8 | accept | Empty `switch (expr) {}` on `int` (with side-effecting selector), `byte`, `short`, `char`, boxed `Integer` (NPE on `null`), and `String` (NPE on `null`) (JLS §14.11) |
| `java8_codegen/SwitchSmallPrims` | 8 | accept | `byte` (including `char` constant `'A'`), `short` (`MIN_VALUE..MAX_VALUE`), `char` (`0..'\uffff'`), and boxed `Byte`/`Short`/`Character` switches with `null` NPE checks (JLS §5.2, §14.11) |
| `java14/SwitchExprDefaultMiddle` | 14 | accept | Colon-form `switch` expression with `default:` in the middle and falling through to `yield`, stacked/multi-label cases, `byte`/`short`/`char` `switch` expressions, and arrow-form `switch` statement with `default` first (JLS §14.11, §15.28) |
| `java14/SwitchExprStringCollide` | 14 | accept | Java 14 `switch` expression on `String` with 4-way positive and negative hash collisions, `default` in middle, empty string case, and `throw` arm (JLS §15.28) |
| `neg_types/SwitchNarrowOverflowCase` | — | reject (line 3) | `byte` switch with out-of-range `case 128:` constant (JLS §14.11.1) |
| `neg_types/SwitchDuplicateConstExpr` | — | reject (line 3) | Duplicate switch case label via constant folding (`case 1 + 2:` and `case 3:`) (JLS §14.11.1) |
| `neg_types/SwitchDuplicateStringUnicode` | — | reject (line 3) | Duplicate `String` switch case label after Unicode escape translation (`case "a":` and `case "\u0061":`) (JLS §3.3, §14.11.1) |
| `neg_types/SwitchLongSelector` | — | reject (line 3) | `switch` with `long` selector expression (JLS §14.11) |
| `neg_types/SwitchWrongEnumLabel` | — | reject (line 5) | Enum `switch` referencing a constant (`E2.C`) from a different enum type (JLS §14.11.1) |
| `neg_release/SwitchQualifiedEnumLabel` | — | reject 8–20 (line 4), accept 21–25 | Qualified enum constant `case E.A:` / `case E.B:` (disallowed before JDK 21, allowed from JDK 21 onward per JEP 441) |

### 2. 3F.5 — Extreme inputs

| Case | Min release | Expected | Covers |
| --- | --- | --- | --- |
| `java8_small/UnicodeIdentAndStr` | 8 | accept | Non-ASCII Unicode class, method, field, and local identifiers (`計算`, `café`, `λ演算`, `π`, `α`, `β`, `値`) plus 2-byte UTF-8, 3-byte UTF-8, embedded NUL, and 4-byte supplementary emoji strings (literal and surrogate escape), printing ASCII-only checks (JLS §3.8, §3.10.5) |
| `java8_codegen/DeepNestedParensBlocks` | 8 | accept | 64-deep arithmetic parens, 32-deep boolean parens, 30-deep nested bare blocks with locals, and 24-deep right-associative ternary chain |
| `java8_codegen/LocalSlotBoundaries` | 8 | accept | Static and instance methods spanning compact slots `0..3` (`*load_0..3`/`*store_0..3`), slot `4`, `long` straddling slots `254..255`, `double`/`int`/`Object` in `wide` slots `256..259`, and narrow/wide `iinc` deltas (`1`, `127`, `-128`, `128`, `-129`, `32767`, `-32768`) (JVMS §2.11.2, §6.5) |
| `java8_codegen/EmptyFinallyEdges` | 8 | accept | Executable `EmptyFinally` edge cases: `return`, propagated/caught `throw`, nested empty `finally` inside loop with `continue`/`break`, `switch` inside `try`, and `try-with-resources` with empty `finally` (JLS §14.20.2) |
| `java8_codegen/LargeSwitchAndConstEdges` | 8 | accept | 100-case gapped `tableswitch` (`0..104`), 64-case sparse `lookupswitch` spanning `Integer.MIN_VALUE..Integer.MAX_VALUE`, and `int`/`long`/`float`/`double` constant-pool encoding boundaries including `-0.0` bits (JVMS §3.10, §4.4) |
| `neg_names/UnicodeInvalidIdent` | — | reject (line 2) | Invalid non-ASCII identifier start character `©` (U+00A9, category `So`) (JLS §3.8) |
| `neg_flow/EmptyFinallyUnreachable` | — | reject (line 7) | Unreachable statement after `try { return; } finally { }` (JLS §14.22) |
| `neg_syntax/UnmatchedDeepParen` | — | reject (line 3) | Deeply nested parenthesized expression missing one closing paren (32 open, 31 close) |

## Notes

- Valid cases are placed under existing `java8_codegen/`, `java8_small/`, and `java14/` groups so `tools/parity.py`'s `min_release()` maps them to `8`, `8`, and `14` respectively, while invalid cases live under `neg_*` (`min_release() == None`).
- All `String.hashCode()` collisions were verified with a 32-bit UTF-16 polynomial hash implementation matching JLS/Javadoc `String.hashCode()`.
- No `tools/parity.py` or `.blood` files were modified.
