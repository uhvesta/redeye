# Audit Reproducer Parity Cases

Small valid and invalid Java reproducers targeting bugs found by the static JLS/JVMS audits of `langserve` and `redeye`. Each case follows the existing `tools/parity.py` directory convention:

- `javaN` / `javaN_topic`: expected to be accepted from release `N` through `25`, with deterministic `main` output and exit code `0`.
- `neg_*`: expected to be rejected at the latest installed release with a diagnostic on line `>= 1`.

**Status:** authored only — these cases have **not** yet been executed against the reference compiler or `redeye`.

| Case | Outcome | Audit ID | Fix Branch / Commit |
|---|---|---|---|
| `neg_types/WildcardNestingInvariance.java` | reject | `java_ty` H-2 (JLS 5.1.10, 4.5.1, 4.10.2) | `langserve` `fix/3e-ls-java-ty-audit` (`26c882c2`; fix pending on `fix/3e-ls-java-ty-fixes`) |
| `neg_types/WildcardArrayAssign.java` | reject | `java_ty` H-3 (JLS 10.1, 5.1.10, 4.10.3) | `langserve` `fix/3e-ls-java-ty-audit` (`26c882c2`; fix pending on `fix/3e-ls-java-ty-fixes`) |
| `java16/PatternFlowLabeledFinally.java` | accept (16+) | `java_bind` / `java_flow` Bugs #1–#5, #9 (JLS 6.3.2, 6.4.1, 14.7, 14.20.2, 14.22) | `langserve` `fix/3e-ls-java-bind-fixes` (`656ddad7`) |
| `java16/PatternDeadBindField.java` | accept (16+) | `java_flow` Bug #6 — dead `FV_BIND` shadowing field writes in `else`, `!(o instanceof String s)`, `\|\|`, `&&`, lambda, blank `final` ctor (JLS 6.3.2, 15.27.2, 16) | `langserve` `fix/3e-ls-java-bind-fixes` (`656ddad7`), `fix/3e-ls-java-flow-write-guard` (`fcf1208e`) |
| `neg_flow/PatternLabelOutOfScope.java` | reject | `java_bind` / `java_flow` Bug #1 — `L: if (!(o instanceof String s)) { break L; }` (JLS 6.3.2.7, 14.7, 14.15; fixed from `return;` which is valid per §6.3.2.7) | `langserve` `fix/3e-ls-java-bind-fixes` (`656ddad7`) |
| `neg_flow/PatternDeadBindBlankFinal.java` | reject | `java_flow` Bug #6 — dead `FV_BIND` masking blank `final` DA/DU (JLS 6.3.2, 16) | `langserve` `fix/3e-ls-java-bind-fixes` (`656ddad7`), `fix/3e-ls-java-flow-write-guard` (`fcf1208e`) |
| `neg_flow/PatternLambdaShadow.java` | reject | `java_flow` Bug #7 — pattern var shadowing enclosing local in lambda (JLS 6.4, 6.4.1) | `langserve` `fix/3e-ls-java-bind-fixes` (`656ddad7`) |
| `neg_modern/PatternGuardShadow.java` | reject | `java_flow` Bug #7 — pattern var shadowing enclosing local in `when` guard (JLS 6.4, 14.11.1) | `langserve` `fix/3e-ls-java-bind-fixes` (`656ddad7`) |
| `neg_flow/PatternSwitchExprLeak.java` | reject | `java_flow` Bug #8 — stale binding bit across `switch` expression (JLS 6.3.1.6) | `langserve` `fix/3e-ls-java-bind-fixes` (`656ddad7`) |
| `neg_access/EnumExtendsInterface.java` | reject | `java_decl` DECL-03 — `enum E extends Runnable` (JLS 8.9) | `langserve` `fix/3e-ls-java-decl-fixes-a` (`1b4ec11d`) |
| `neg_modern/RecordCompactSuper.java` | reject | `java_decl` DECL-05 — `super()` in record compact constructor (JLS 8.10.4.2) | `langserve` `fix/3e-ls-java-decl-fixes-a` (`1b4ec11d`) |
| `neg_access/EnumRedeclareValues.java` | reject | `java_decl` DECL-06 — user-declared enum `values()` / `valueOf(String)` (JLS 8.9.3) | `langserve` `fix/3e-ls-java-decl-fixes-a` (`1b4ec11d`) |
| `neg_names/DuplicateEnumConst.java` | reject | `java_decl` DECL-01 — duplicate enum constant and field (JLS 8.3, 8.9.1) | `langserve` `fix/3e-ls-java-decl-fixes-a` (`1b4ec11d`) |
| `neg_names/DuplicateRecordField.java` | reject | `java_decl` DECL-01 — duplicate record component and static field (JLS 8.10.1) | `langserve` `fix/3e-ls-java-decl-fixes-a` (`1b4ec11d`) |
| `neg_access/AnonOverrideFinal.java` | reject | `java_decl` DECL-07 — anonymous class overriding `final` / weaker access (JLS 8.4.8, 15.9.5) | `langserve` `fix/3e-ls-java-decl-audit` (`8cfb2827`; fix pending on `fix/3e-ls-java-decl-fixes-b`) |
| `neg_access/EnumDefaultConflict.java` | reject | `java_decl` DECL-10 — enum diamond `default` conflict (JLS 8.4.8.4, 8.9) | `langserve` `fix/3e-ls-java-decl-audit` (`8cfb2827`; fix pending on `fix/3e-ls-java-decl-fixes-b`) |
| `java8_types/DiamondCloseDisjoint.java` | accept (8+) | `java_throw` B3 — diamond `AutoCloseable` with disjoint/overlapping `close()` `throws` (JLS 9.4.1.3, 14.20.3.1) | `langserve` `fix/3e-ls-java-throw-b3-fix` (`31b0b153`) + `fix/3e-ls-java-throw-b3-companion` (`c3852940`) |
| `neg_exceptions/DiamondCloseNeverThrown.java` | reject | `java_throw` B3 — `never-thrown` catch on disjoint diamond `AutoCloseable` (JLS 9.4.1.3, 14.20.3.1) | `langserve` `fix/3e-ls-java-throw-b3-fix` (`31b0b153`) + `fix/3e-ls-java-throw-b3-companion` (`c3852940`) |
| `java9/ConcatLoneSurrogate.java` | accept (9+) | `gen` B-1 — lone surrogate `\uD800` / `\uDFFF` in `indy` concat (JLS 5.1.11) | `redeye` `fix/3e-gen-box-bugs-fix` (`fa086b1`) |
| `java9/ConcatNullSideEffect.java` | accept (9+) | `gen` B-2 — non-trivial `null`-typed operand side effects in `indy` concat (JLS 15.18.1, 15.25) | `redeye` `fix/3e-gen-box-bugs-fix` (`fa086b1`) |
| `java9/ConcatOver200Dynamic.java` | accept (9+) | `gen` B-3 — 200 and >200 dynamic `indy` concat slots including `Object +=` (`StringConcatFactory` spec) | `redeye` `fix/3e-gen-box-bugs-fix` (`fa086b1`) |
| `java21/NullInstanceofPattern.java` | accept (21+) | `gen` B-10 — `null instanceof String s` (JLS 21 §15.20.2; rejected in 16–20 as unconditional pattern) | `redeye` `fix/3e-gen-pattern-b6-fix` (`0fd53bb`) |
| `java21/SwitchGuardPatternJoin.java` | accept (21+) | `gen` B-5 — joined record pattern `switch` cases with `when`-guard and unblocked body pattern vars | `redeye` `fix/3e-gen-audit-tail-fixes` (`5b89ec8`) |
| `java8_codegen/SelfStringCompoundAssign.java` | accept (8+) | `gen` Rank #15 — self-referential `String +=` on instance field (`gen/expr.blood:1082`) | `redeye` `fix/3e-gen-refusal-audit` (`2d49308`; unfixed) |
| `java8_codegen/ProtectedWrapperCompound/` | accept (8+) | `gen` Rank #15 — `++`/`--`/`+=` on inherited `protected` field via `super` wrapper (`gen/expr.blood:1227`) | `redeye` `fix/3e-gen-refusal-audit` (`2d49308`; unfixed) |
| `java21/TryCatchRecordPattern.java` | accept (21+) | `gen` `adcf720` — `try-with-resources` `catch` block record pattern and `MatchException` wrapping | `redeye` `fix/3e-gen-flow-catch-record-fix` (`adcf720`) |
| `java8_types/SourceRepeatableRuntimeContainer.java` | accept (8+) | `gen` `38bca58` — `SOURCE` repeatable annotation inside `RUNTIME`/`CLASS` container (JLS 9.6.3, 9.6.4.2, 9.7.5) | `redeye` `fix/3e-gen-anno-repeat-fix` (`38bca58`) |
