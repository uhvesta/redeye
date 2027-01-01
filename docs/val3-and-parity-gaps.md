# Validation Round 3 Candidates & JDK 17/21/24/25 Parity-Case Gaps

Prepares `tools/corpus/val_round3.tsv` (10 unseen, permissive-license Java repositories) and audits remaining clean-room coverage gaps in `tools/parity_cases/` for JDK 17, 21, 24, and 25.

## 1. Validation Round 3 Cohort (`tools/corpus/val_round3.tsv`)

All 10 entries are **disjoint** (by both `name` and repository URL) from `tools/corpus/repos.tsv`, `tools/corpus/val_round1.tsv`, and `tools/corpus/val_round2.tsv`, and match the exact 5-column TSV schema consumed by `tools/corpus/corpus.py` (`name`, `url`, `revision`, `release`, `files compared`).

Notes on related-but-distinct repos already in `repos.tsv`:
- `repos.tsv` contains `jooq-joor` (`jOOQ/jOOR`), distinct from `jooq` (`jOOQ/jOOQ`).
- `repos.tsv` contains `quarkus-http` (`quarkusio/quarkus-http`), distinct from `quarkus` (`quarkusio/quarkus`).

`files compared` is set to `0` as an unrun integer placeholder so `load_tsv()` in `tools/corpus/corpus.py` parses cleanly before Round 3 populates measured counts.

| Repo | License | Release | Primary Validation Focus |
|---|---|---|---|
| `FastCSV` | MIT | 17 | Small zero-dependency modern Java 17 library; `module-info.java`, records, sealed types, switch expressions, lambdas, enums, varargs |
| `cassandra` | Apache-2.0 | 17 | Very large distributed database (`REMAINING.md` §6); concurrency, nested inner classes, enums, varargs, generics, lambdas, switch expressions |
| `flink` | Apache-2.0 | 17 | Very large streaming engine (`REMAINING.md` §6); heavy generics, lambdas, nested inner classes, enums, varargs |
| `hibernate-orm` | Apache-2.0 | 17 | ORM + annotation-processor ecosystem (`REMAINING.md` §6); records, switch expressions, enums, varargs, generics, lambdas |
| `jooq` | Apache-2.0 | 25 | Extreme generics and F-bounded type inference (`REMAINING.md` §6); `module-info.java`, heavy varargs, enums (build file sets `<release>25</release>`) |
| `kafka` | Apache-2.0 | 17 | Very large messaging platform (`REMAINING.md` §6); high record density, sealed types, switch expressions, lambdas, enums |
| `micronaut-core` | Apache-2.0 | 25 | Annotation-processor/DI framework (`REMAINING.md` §6); high record, sealed-type, lambda, and arrow-switch density (`sourceCompatibility = VERSION_25`) |
| `quarkus` | Apache-2.0 | 21 | Cloud-native framework + annotation processors (`REMAINING.md` §6); records, sealed types, switch expressions, lambdas, varargs, enums |
| `spring-framework` | Apache-2.0 | 17 | Flagship Gradle repo (`REMAINING.md` §6); generics, varargs, lambdas, records, switch expressions (`DEFAULT_RELEASE_VERSION = 17`) |
| `trino` | Apache-2.0 | 24 | Very large SQL query engine (`REMAINING.md` §6); `<project.build.targetJdk>24</project.build.targetJdk>`, `module-info.java`, sealed types, records, arrow switches, enums |

### Revision Pinning & Runner Caveats

- All 10 revisions currently in `tools/corpus/val_round3.tsv` are pinned from verified upstream checkouts (no fabricated SHAs).
- **If any row is added or replaced with an unverified revision marked `TBD`, that SHA must be pinned via `git ls-remote <url> HEAD` (or a fresh clone + `git rev-parse HEAD`) before running Round 3 (`tools/corpus/corpus.py sync`).**
- **JDK runner requirement:** `jooq` (`25`) and `micronaut-core` (`25`) target Java 25 in their build configurations, and `trino` targets Java 24 (`24`). If Round 3 runs on a JDK 24-only host, compile `jooq`/`micronaut-core` with JDK 25 installed or temporarily override `--release` only after verifying source compatibility.
- **Excluded / optional backups (not in `val_round3.tsv`):**
  - `hadoop` (`https://github.com/apache/hadoop.git`, Apache-2.0, release 17, verified SHA `c7c39dbf627d9ac3f8c84e41d0f0681e7ad501cb`) — backup very large distributed infra repo.
  - `spring-boot` (`https://github.com/spring-projects/spring-boot.git`, Apache-2.0, release 17, verified SHA `f92bec5ab820fa1a8792bcae369f93748d67206e`) — backup Maven/Gradle ecosystem repo.
  - `msgpack-java` (`https://github.com/msgpack/msgpack-java.git`, Apache-2.0, release 17, verified SHA `0a15692c14cf14c9b7256a667a310e0b7026d2b2`) — backup compact serialization library.
  - `apache/spark` (`https://github.com/apache/spark.git`, Apache-2.0, SHA **`TBD`**) — uncloned `REMAINING.md` §6 candidate; pin via `git ls-remote` before use.
  - `JSON-java` (`stleary/JSON-java`) — intentionally excluded because it uses the non-standard Public Domain / JSON License rather than MIT/Apache-2.0/BSD.
- **License note for reduced cases:** Per `REMAINING.md` §6, verify Apache-2.0/MIT attribution requirements (or author a clean-room minimal case from scratch) before copying any reduced test into `tools/parity_cases/`. Never read or test against OpenJDK/javac GPL sources.

## 2. Clean-Room `tools/parity_cases/` Coverage Audit (JDK 17 / 21 / 24 / 25)

Existing directories checked: `java14/`, `java15/`, `java16/`, `java17/`, `java21/`, `java22/`, `java25/`, `jdk_versions/`, `neg_modern/`, `neg_release/`. (Note: there is currently **no `java24/` directory**.)

### JDK 17 (final)
Existing: `java17/Sealed.java`, `java17/SealedSmall.java`, plus `jdk_versions/{ConcatDiff,CondLubFrames,ControlFlow,LambdaRef,MandatedParams,ModuleRequires,RecordMethods,SwitchEnumExt,SwitchEnumOwn,SwitchString}`.

Gaps lacking dedicated clean-room cases:
- **Multi-file / cross-package sealed hierarchies:** `permits` across separate `.java` compilation units in the same package, and across packages inside a named JPMS module (`module-info.java`).
- **Generic sealed hierarchies:** e.g., `sealed interface Expr<T> permits Lit<T>, Add<T>` with wildcard/bounded type arguments and abstract sealed base classes with constructors/fields.
- **Always-strict floating-point (JEP 306) at `--release 17`:** no JDK 17+ parity case isolating classfile 61 `strictfp` / `ACC_STRICT` removal behavior (the only `strictfp` mention is in `java8_codegen/StaticNested.java`).

### JDK 21 (final)
Existing: 16 cases in `java21/` (`PatternSwitch*`, `RecordPattern*`, `SealedSwitch`, `SwitchGuard*`, `TryCatchRecordPattern`, `JumpLines`, `ManyBounds`, `MeetTypes`, `YieldLines`, `YieldType`) plus `jdk_versions/{SwitchPatterns,RecordPrimPattern}` and `neg_release/SwitchQualifiedEnumLabel.java`.

Gaps lacking dedicated clean-room cases:
- **Qualified enum constant labels (JEP 441) positive edge cases:** `PatternSwitch.java` only exercises simple same-class `E.X`/`E.Y`; there is no positive case with **cross-package** qualified enum labels, combined `case E.A, E.B ->` labels, or `when` guards on qualified enum labels.
- **Nested record-pattern exhaustiveness on sealed components:** e.g., `record Wrap(S s)` (where `S` is sealed with 2 subtypes) switched exhaustively via `case Wrap(A)` / `case Wrap(B)` without `default`, including `MatchException` on `null` inner component.
- **Record patterns with inferred / omitted generic type arguments:** `RecordPatterns.java` writes explicit type arguments (`Box<Box<String>>`, `Pair<? extends Number, Object>`); no case exercises diamond-like inferred `case Box(var x)` against bounded wildcards or nested parameterized types.
- **Guard exception vs accessor `MatchException` distinction:** `TryCatchRecordPattern.java` checks `MatchException` wrapping when a record accessor throws, but no case contrasts that with a `when` guard throwing directly (must propagate unwrapped).
- **Negated / compound flow scoping for nested record patterns:** e.g., `if (!(o instanceof Outer(Inner(int x), String s))) return;`, `||`, and ternary branches with nested bindings.
- **Negative multi-label pattern cases (`neg_modern/`):** e.g., `case A a, B b ->` (multiple pattern labels) or `case String s, null ->` (disallowed order/mix).

### JDK 22 / 24 (final)
Existing: `java22/Unnamed*.java`, `jdk_versions/UnnamedVars.java`, `neg_release/Unnamed22.java`. **No `java24/` directory exists.**

Gaps lacking dedicated clean-room cases:
- **Unnamed variable/pattern negative cases (`neg_modern/`):** referencing `_` in an expression, using `_` as a type/method/field/type-parameter/record-component name, or referencing `_` inside a `when` guard (JEP 456).
- **Generic nested unnamed patterns & bytecode slot/LVT checks:** verifying `_` emits no `LocalVariableTable` entry and behaves identically under JDK 22/24/25.
- **Primitive record-pattern exhaustive coverage across JDK 24 `prim_pattern_check`:** `jdk_versions/RecordPrimPattern.java` covers `int`/`long`/`double` in `instanceof`, but lacks `byte`, `short`, `char`, `boolean`, `float` and nested primitive record patterns inside `switch` expressions.
- **Mixed lambda/method-ref numbering across nested classes, static initializers, and record methods:** expanding beyond `jdk_versions/LambdaRef.java` to track JDK 24 per-method counter reset behavior.
- **`module-info.class` `requires_version` beyond `java.base`:** `jdk_versions/ModuleRequires/` only tests `java.base`; lacks user-module `requires`, `requires transitive`, `uses`, and `provides`.
- **JDK 22/23 boundary verification:** per `docs/jdk-version-diffs.md`, JDK 22 and 23 were not installed during prior verification, so exact gate boundaries between 21 and 24 remain untested on those binaries.

### JDK 25 (final)
Existing: `java25/{CompactSource,FlexibleCtors,FlexibleSmall,InstanceMain,ModuleImport,ModuleImportSmall}.java`, `jdk_versions/{CondLubFrames,FlexCtors}`, `neg_release/Lambda25Stuff.java`.

Gaps lacking dedicated clean-room cases:
- **JEP 511 (`import module`):**
  - Ambiguity resolution when two imported modules export the same simple name (e.g., `java.base` + `java.sql` or `java.desktop`), disambiguated by a single-type import.
  - Precedence rules: same-package > single-type import > single-static / pkg on-demand > `import module`.
  - `requires transitive` re-exports (`import module java.se;` and a user-defined multi-module fixture).
  - Negative cases (`neg_modern/` and `neg_release/`): `import module` rejected at `--release 24`, missing module, unresolved ambiguous reference.
- **JEP 512 (Compact Source Files & Instance `main`):**
  - `java.lang.IO` (`IO.println` / `IO.print` / `IO.readln`) and implicit `import module java.base;` (using `List`/`Map`/`Stream` without imports) in a compact source file.
  - Launch precedence matrix across `static main(String[])`, `static main()`, instance `main(String[])`, instance `main()`, inherited `main`, and package-private/protected visibility.
  - Negative cases (`neg_modern/` and `neg_release/`): `package` declaration in a compact source file, missing `main`, `private`/`abstract` `main`, inaccessible no-arg constructor, and `--release 24` rejection of compact source files.
- **JEP 513 (Flexible Constructor Bodies):**
  - Field-initializer ordering check (field initializers execute after `super()` returns, not before prologue) and assigning own uninitialized fields before `super()`.
  - Generic subclass prologue (`class Sub<T> extends Base<T>`), multi-level `this(...)` -> `super(...)` delegation across 3 classes, and enum constructor `this(...)` prologue.
  - Negative cases (`neg_modern/` and `neg_release/`): reading `this.field` or calling instance methods or capturing `this` in a lambda before `super()`, `return;` in prologue, assigning a field that has an initializer in prologue, `super()` inside `try`/`if`/loop, and `--release 24` rejection.
- **JDK 25 `CondLubFrames` sharper LUB frames:** `jdk_versions/CondLubFrames.java` checks switch expression `(String, Integer)` and `<U extends Serializable>`, but lacks ternary conditional `(b ? s : i)` with primitive boxing, nested switch+ternary, and `<U extends Comparable<U>>` runtime verification.
