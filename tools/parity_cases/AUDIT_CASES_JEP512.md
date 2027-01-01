# Parity Audit Cases (JEP 512)

Clean-room JDK 25 parity cases covering JEP 512 (Compact Source Files and Instance `main` Methods) and `java.lang.IO`. None of the case IDs overlap existing `java25/`, `neg_release/`, or `neg_modern/` entries.

> **Status:** Pure-authoring batch (**UNRUN**). These cases have **NOT** been executed against `javac`, `redeye`, or `tools/parity.py`.

## Cases

| Case | Min release | Expected | Covers |
| --- | --- | --- | --- |
| `java25/CompactSourceHelper` | 25 | accept | Compact source file with instance field, two instance helper methods, and `void main()` (JLS §7.3, §8.1.8, JEP 512) |
| `java25/CompactSourceIO` | 25 | accept | Compact source file calling `IO.print(Object)`, `IO.println(Object)` (including `IO.println(42)` autoboxing `int` to `Integer`), `IO.println()`, `IO.println((Object) null)`, and `java.lang.IO.println(Object)` with no imports (JEP 512, `java.lang.IO` JDK 25 Javadoc) |
| `java25/OrdinaryClassIO` | 25 | accept | Ordinary class calling `IO.print(Object)`, `IO.println(Object)` (including `IO.println(7)` autoboxing `int` to `Integer`), `IO.println()`, and `java.lang.IO.println(Object)` with no imports (JEP 512, `java.lang.IO` JDK 25 Javadoc) |
| `neg_release/NegReleaseCompactSource` | — | reject 8–24 (line 1), accept 25 | Compact source file with field, helper method, and `void main()`; uses `System.out.println` so release 24 rejection isolates compact-source syntax |
| `neg_modern/NegCompactBarePrintln` | — | reject (line 2) | Bare `println("hi")` in compact source file without `IO.` qualifier or static import (JEP 512 final dropped implicit static import of `IO.*`) |
| `java25/CompactStemVar` | 25 | accept | Filename-sensitive directory case containing `var.java` (contextual keyword is a valid `Identifier` under JLS 25 §3.8 / §8.1.8; moved from `neg_modern/NegCompactStemVar` after JDK 25 `javac` accepted it) |
| `java25/CompactStemRecord` | 25 | accept | Filename-sensitive directory case containing `record.java` (contextual keyword is a valid `Identifier` under JLS 25 §3.8 / §8.1.8; moved from `neg_modern/NegCompactStemRecord` after JDK 25 `javac` accepted it) |

## Harness Convention & Verification Notes

- `tools/parity.py`'s `load_cases()` maps `<group>/<CaseName>/` directories to case ID `<group>/<CaseName>` and passes all contained `*.java` files verbatim to both reference `javac` and `redeye`. That supports filename-sensitive cases such as `java25/CompactStemVar/var.java` and `java25/CompactStemRecord/record.java` without changing `tools/parity.py`.
- **Spec wording confirmed for `var.java` / `record.java`:** JLS 25 §8.1 requires explicit class names to be a `TypeIdentifier` (§3.8, which excludes `permits`, `record`, `sealed`, `var`, and `yield`), whereas JLS 25 §8.1.8 specifies that an implicitly declared class's name is a "valid identifier (§3.8) determined by the host system." JDK 25 `javac` accepted both `var.java` and `record.java` (`task-6728`), confirming contextual keywords are permitted as compact source file stems. Both cases were moved to `java25/` (note: `gen/jep512.blood`'s `is_valid_implicit_stem` still checks `is_restricted_type_name` and should be relaxed to match JLS 25 §8.1.8).
- On a JDK 24 host, `tools/parity.py` uses `--release 24 --enable-preview` (`proxy=1`) as an unverified stand-in for release 25. JEP 495 (JDK 24 preview) placed `IO` in `java.io` and implicitly imported its static methods, so `CompactSourceIO`, `OrdinaryClassIO`, and `NegCompactBarePrintln` reflect JEP 512 final (JDK 25) and require JDK 25+ for authoritative corpus checks.
- No `IO.readln` calls are included because `ParityServer` captures `System.out` with no interactive stdin.
- No `.blood` files were modified; `tools/parity.py` only adds `-Duser.language=en` to `ParityServer`'s `java` launch args for locale-safe `ERR_LINE` matching.
