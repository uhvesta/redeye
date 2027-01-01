# Parity Audit Cases (JEP 512)

Clean-room JDK 25 parity cases covering JEP 512 (Compact Source Files and Instance `main` Methods) and `java.lang.IO`. None of the case IDs overlap existing `java25/`, `neg_release/`, or `neg_modern/` entries.

> **Status:** Pure-authoring batch (**UNRUN**). These cases have **NOT** been executed against `javac`, `redeye`, or `tools/parity.py`.

## Cases

| Case | Min release | Expected | Covers |
| --- | --- | --- | --- |
| `java25/CompactSourceHelper` | 25 | accept | Compact source file with instance field, two instance helper methods, and `void main()` (JLS §7.3, §8.1.8, JEP 512) |
| `java25/CompactSourceIO` | 25 | accept | Compact source file calling `IO.print(Object)`, `IO.println(Object)`, `IO.println()`, `IO.println((Object) null)`, and `java.lang.IO.println(Object)` with no imports (JEP 512, `java.lang.IO` JDK 25 Javadoc) |
| `java25/OrdinaryClassIO` | 25 | accept | Ordinary class calling `IO.print(Object)`, `IO.println(Object)`, `IO.println()`, and `java.lang.IO.println(Object)` with no imports (JEP 512, `java.lang.IO` JDK 25 Javadoc) |
| `neg_release/NegReleaseCompactSource` | — | reject 8–24 (line 1), accept 25 | Compact source file with field, helper method, and `void main()`; uses `System.out.println` so release 24 rejection isolates compact-source syntax |
| `neg_modern/NegCompactBarePrintln` | — | reject (line 2) | Bare `println("hi")` in compact source file without `IO.` qualifier or static import (JEP 512 final dropped implicit static import of `IO.*`) |
| `neg_modern/NegCompactStemVar` | — | reject | Filename-sensitive directory case containing `var.java` (restricted identifier, not a `TypeIdentifier` per JLS §3.8 / §8.1.8) |
| `neg_modern/NegCompactStemRecord` | — | reject | Filename-sensitive directory case containing `record.java` (restricted identifier, not a `TypeIdentifier` per JLS §3.8 / §8.1.8) |

## Harness Convention & Verification Notes

- `tools/parity.py`'s `load_cases()` maps `<group>/<CaseName>/` directories to case ID `<group>/<CaseName>` and passes all contained `*.java` files verbatim to both reference `javac` and `redeye`. That supports filename-sensitive cases such as `neg_modern/NegCompactStemVar/var.java` and `neg_modern/NegCompactStemRecord/record.java` without changing `tools/parity.py`.
- `tools/parity.py`'s `check_corpus()` requires rejected cases to report a line number `>= 1` on their first error (`ERR_LINE`). When running on JDK 25, verify that `javac --release 25` rejects both `var.java` and `record.java` and reports a line number `>= 1` on those diagnostics.
- On a JDK 24 host, `tools/parity.py` uses `--release 24 --enable-preview` (`proxy=1`) as an unverified stand-in for release 25. JEP 495 (JDK 24 preview) placed `IO` in `java.io` and implicitly imported its static methods, so `CompactSourceIO`, `OrdinaryClassIO`, and `NegCompactBarePrintln` reflect JEP 512 final (JDK 25) and require JDK 25+ for authoritative corpus checks.
- No `IO.readln` calls are included because `ParityServer` captures `System.out` with no interactive stdin.
- No `tools/parity.py` or `.blood` files were modified.
