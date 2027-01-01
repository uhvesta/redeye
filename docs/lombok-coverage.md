# Lombok Coverage Audit (3B.1)

Audit of native Lombok support in `06a1110` (`cli/lombok.blood`, `cli/sneaky.blood`, `cli/typed.blood`) against the 185-repo corpus (`tools/corpus/repos.tsv`) plus `val_round1` (10 repos) and `val_round2` (10 repos, on `work/merge`).

> Note: `tools/parity.py --check-corpus` treats every directory under `tools/parity_cases/` as a javac-only release/negative test group, so Lombok unit/guard tests live in `cli/lombok_tests.blood` rather than `tools/parity_cases/lombok/`.

## 1. Corpus Summary

- **Repositories scanned:** 205 (185 corpus + 10 `val_round1` + 10 `val_round2`).
- **Consumer repos with actual Lombok usage:** 16 repos, **1,409 Java files** (excluding the `lombok` repository itself).
  - Baseline Linux fallback list (14 repos marked `Lombok annotation` in the pre-`06a1110` baseline):
    - 11 consumer repos: `paascloud-master` (328 files), `eladmin` (191), `testcontainers-java` (148), `COLA` (128), `SpringBlade` (116), `so-novel` (55), `JustAuth` (44), `feign` (24), `zuul` (19), `SpringBoot-Labs` (6), `SpringAll` (2).
    - 2 string/comment/reflection-only repos (no Lombok annotations used): `Mapper` (`addImportedType("lombok.*")` in a code generator), `error-prone` (checks `lombok.Generated` / class names).
    - 1 self-hosted repo: `lombok` (532 `test/transform/resource/*/before/*.java` files, plus compiler source and 10 fixture `lombok.config` files).
  - Additional consumer repos outside the 14-repo baseline fallback list:
    - `val_round2`: `cyclops` (333 files). (`maven` contains 1 test string literal `"lombok.version"`.)
    - `val_round1`: none.
    - `corpus185`: `webmagic` (7), `mapstruct` (4, under `lombokModuleTest`), `jdbi` (2, plus 1 `lombok.config`), `snakeyaml` (2). (`javaparser-java`, `rules_jvm_external`, and `spotbugs` only contain string/javadoc/descriptor references.)

## 2. What `06a1110` Handles Natively vs Refuses

### Handled natively (when jar matches Lombok 1.18.38 BLAKE3)

| Category | Supported in `06a1110` | Key restrictions / fallback conditions |
|---|---|---|
| Accessors | `@Getter` (incl. `lazy = true`), `@Setter`, `@Data`, `@Value`, `@With` | `lazy = true` requires `private final` single initialized field; `@With` rejects deprecated/static/abstract/fluent-boolean fields; `@Data`/`@Value` on non-classes fall back |
| Constructors | `@NoArgsConstructor` (incl. `force = true`), `@RequiredArgsConstructor`, `@AllArgsConstructor` | `access`, `staticName`, `force` (no-args only); rejects `@Builder.Default` with non-all-args |
| Object methods | `@ToString` (`.Exclude`, `.Include(name, rank)`), `@EqualsAndHashCode` (`.Exclude`, `.Include` w/o args) | `callSuper`, `exclude`, `of`, `includeFieldNames` (`@ToString`), `doNotUseGetters`, `onlyExplicitlyIncluded`; omits `callSuper` on a subclass -> warning fallback unless `-nowarn` |
| Builders | `@Builder` (class, static method, constructor), `@Builder.Default`, `@Singular` | `@Builder.Default` rejects generics/arrays; `@Singular` supports `List`/`Collection`/`Iterable`/`Set`/`Map` and simple plural endings; rejects `toBuilder` with defaults/generics/`@Singular` |
| Modifiers / utility | `@UtilityClass`, `@FieldDefaults`, `@NonFinal`, `@PackagePrivate`, `@Accessors` | `@UtilityClass` rejects ctors/args/other non-extern Lombok annos; `@FieldDefaults` rejects `@Value`; `@Accessors` allows `fluent` and `chain` only |
| Control flow / runtime | `@NonNull`, `@Synchronized`, `@Cleanup`, `@SneakyThrows` | `@Synchronized` rejects combining with `@SneakyThrows` on one method; `@Cleanup` requires single local decl with `=`; `@SneakyThrows` rewrites bytecode via `cli/sneaky.blood` |
| Logging | `@Slf4j`, `@Log4j2`, `@Log4j`, `@CommonsLog`, `@JBossLog`, `@Log` (`lombok.extern.java.Log`) | `topic` only, at most 1 log annotation, no existing `log` field |
| Marker | `@Generated` | Accepted as no-op |
| `lombok.config` | `config.stopBubbling = true`, `lombok.addLombokGeneratedAnnotation = true`, blanks, `#` comments | Any other line causes `plain_config` to return `false` and hands files under that dir to `javac` |

### Refused or blurred by `06a1110`

- **Version gate (`cli/typed.blood` `LOMBOKS`):** Only the BLAKE3 digest of Lombok `1.18.38` is allowlisted. Any other Lombok JAR falls back to `javac`.
- **Refused (`u.no`, body/annotation unsupported):** `lombok.val`, `lombok.var`, `lombok.experimental.var`, `lombok.CustomLog`, `lombok.extern.slf4j.XSlf4j`, `lombok.extern.flogger.Flogger`, `lombok.extern.jackson.Jacksonized`, and `onMethod`/`onMethod_`/`onParam`/`onParam_`/`onConstructor`/`onConstructor_` arguments.
- **Blurred (`u.vague`, member signature unknown -> propagates to dependents):** `lombok.experimental.Wither`, `lombok.experimental.Delegate`, `lombok.experimental.SuperBuilder`, `lombok.experimental.ExtensionMethod`, `lombok.experimental.FieldNameConstants` (`.Include`/`.Exclude`), `lombok.experimental.StandardException`, `lombok.experimental.WithBy`, `lombok.experimental.Helper`, `lombok.experimental.Tolerate`, `lombok.Locked` (`.Read`/`.Write`), `lombok.Builder.ObtainVia`, `lombok.Builder(setterPrefix=...)`, `lombok.experimental.Accessors(prefix=..., makeFinal=...)`.
- **Subtle gap found during audit:** `lombok.extern.jackson.Jacksonized` is missing from `LOGS` in `cli/lombok.blood`. Explicit `import lombok.extern.jackson.Jacksonized;` is caught and refused via `u.singles`, whereas a wildcard `import lombok.extern.jackson.*;` would resolve `@Jacksonized` to `"?Jacksonized"` instead of `"lombok.extern.jackson.Jacksonized"`.
- **Warning-gated fallbacks (`Un.warn`, native only with `-nowarn`):** `@EqualsAndHashCode` / `@Data` on a subclass without explicit `callSuper`, `@Builder` skipping initialized non-defaulted fields, `@SneakyThrows` on empty bodies, and classes defining only one of `equals`/`hashCode`.

### Follow-up fixes on `fix/3b1-lombok-fixes`

- **`lombok.extern.jackson.Jacksonized` wildcard import:** added to `LOGS` in `cli/lombok.blood`, so `import lombok.extern.jackson.*;` + `@Jacksonized` resolves to `"lombok.extern.jackson.Jacksonized"` and refuses cleanly (`left != ""`, `blur == ""`) instead of resolving to `"?Jacksonized"`.
- **`lombok.experimental.Wither`:** supported as an alias of `lombok.With` on classes and fields. Black-box `javac` + `javap -p -v` checks across Lombok `1.18.30`–`1.18.48` confirmed identical bytecode to `@With` for standalone class/field, generic, and `@NonNull` uses, and uncovered a Lombok quirk: class-level `@Wither` (and `@With`) only checks field-level `@With`, not field-level `@Wither` (so `@Wither` class + `@Wither(AccessLevel.NONE)` field still generates a `public` wither). Field-level `@Wither` on a class carrying `@With`/`@Wither` is therefore blurred (`u.vague`) to avoid duplicate methods or divergence.
- **Qualified `lombok.val` / `lombok.var` / `lombok.experimental.var`:** kept refused (not rewritten to `final var`, which requires Java 10+ and differs semantically from `lombok.val`, e.g., `val x = null;` and enhanced-for/non-denotable types). `Un.rest` now walks back dotted qualifiers so qualified `lombok.val`/`lombok.var`/`lombok.experimental.var` are refused even without imports.
- **Lombok JAR BLAKE3 allowlist (`cli/typed.blood` `LOMBOKS`):** black-box `javac` (JDK 21) + `javap -p -v` comparisons across `@Getter`, `@Setter`, `@Data`, `@Value`, `@Builder` (incl. `.Default`, `@Singular`, `toBuilder`), `@AllArgsConstructor`, `@NoArgsConstructor` (incl. `force`, `staticName`), `@RequiredArgsConstructor`, `@EqualsAndHashCode`, `@ToString`, `@Slf4j`, `@With`, `@Wither`, `@Getter(lazy = true)`, `@UtilityClass`, `@FieldDefaults`, `@Accessors`, `@Synchronized`, `@Cleanup`, `@SneakyThrows`, and `@NonNull`:
  - **Added (0 diffs vs `1.18.36` across all compiled classes; `1.18.38` itself was not cached locally for direct re-run, and sits between `1.18.36` and `1.18.42`):**
    - `1.18.34`: `efa733af44e0112aac63c41aee799340a70505030be77adcdee74f795cd385a4`
    - `1.18.36`: `6a9f0945d973adedc4c79d1451ae95ab6d28ad67db228f5106e97d9a90785fa7`
    - `1.18.42`: `1d1f2bac1652dc073e2800d1f10fc231918517d9db13dde9f52f2a1cd40665ec`
    - `1.18.48`: `209eb298f2f6fd6f78255bd7b378376e5c9f0f45a1f6661528c9d7d353e097eb`
  - **Excluded (version-specific bytecode differences):**
    - `1.18.30` (`4b19cf7e118d4bf4d9a8028c740a724ff493714505acdf3a4fd10f5cf532b8a8`): defaults `lombok.addLombokGeneratedAnnotation = false` (all 20 classes differ), and even with `lombok.addLombokGeneratedAnnotation = true`, `@SneakyThrows` still emits `lombok.Lombok.sneakyThrow` instead of matching `cli/sneaky.blood`.
    - `1.18.32` (`01921c69913f892f22a17d0160919a88da6f0a984c0aa99cf420a9f8f6f4cb59`): defaults `lombok.addLombokGeneratedAnnotation = false` (all 20 classes lack `@lombok.Generated`; matches `1.18.34+` only when `lombok.addLombokGeneratedAnnotation = true` is explicitly configured).
  - (Note: on JDK 25 `--release 21`, `1.18.34`/`1.18.36` exited rc=3 due to JDK 25 internals, whereas `1.18.42`/`1.18.48` succeeded and matched each other identically, with only two `javac 25` differences vs JDK 21: an extra `LineNumberTable` entry in `Effects.class` and `StackMapTable` `java/io/Serializable` vs `java/lang/Object` in `LazyGetter.class`.)

## 3. Missing Features Ranked by Repo & File Count

### A. Consumer Repos (16 repos, 1,409 files — excluding `lombok` itself)

| Rank | Missing / Refused Feature | Repos | Files | Occs | Affected Repos | Status in `06a1110` |
|---:|---|---:|---:|---:|---|---|
| 1 | Jar version pin != `1.18.38` | >=10* | — | — | `COLA` (`1.18.22`/`1.18.34`), `JustAuth` (`1.18.30`), `SpringBoot-Labs` (`1.18.12`), `cyclops` (`1.18.4`), `feign` (`1.18.48`), `paascloud-master` (`1.16.14`), `snakeyaml` (`1.18.42`), `so-novel` (`1.18.42`), `webmagic` (`1.18.32`), `zuul` (`1.18.42`) | Rejected by `LOMBOKS` BLAKE3 allowlist |
| 2 | `lombok.val` | 2 | 27 | 101 | `cyclops` (16 explicit + wildcard), `feign` (17) | Refused (`Un.rest`) |
| 3 | `lombok.experimental.Wither` | 1 | 45 | 58 | `cyclops` | Blurred (`Un.rest`); only `lombok.With` is implemented |
| 4 | `lombok.experimental.Delegate` | 1 | 9 | 9 | `testcontainers-java` (`types=` 6 files, `excludes=` 1 file) | Blurred (`Un.rest`) |
| 5 | `onMethod_` on `@Getter`/`@Setter` | 1 | 2 | 2 | `eladmin` (`Menu.java`, `MenuDto.java`: `@JsonProperty("iFrame")`) | Refused (`Un.take`) |
| 6 | `lombok.config`: `lombok.copyableAnnotations` | 1 | — | 3 keys | `jdbi` (`e2e/src/test/java/org/jdbi/v3/e2e/lombok/lombok.config`) | Refused (`plain_config`) |

\*Only `mapstruct` (`1.18.38`) and `testcontainers-java` (mixes `1.18.30` and `1.18.38`) pin `1.18.38` directly in build files; `SpringAll`, `SpringBlade`, `eladmin`, and `jdbi` inherit versions from parent/external properties.

**Warning-only fallbacks observed in consumer repos (native only with `-nowarn`):**
- `@Data` on a subclass without `@EqualsAndHashCode`: **4 repos, 45 files** (`COLA` 39, `JustAuth` 3, `testcontainers-java` 2, `eladmin` 1).
- `@EqualsAndHashCode` on a subclass without explicit `callSuper`: **1 repo, 5 files** (`cyclops`).
- (Note: `@EqualsAndHashCode(callSuper = true)` is used in 3 repos / 89 files — `paascloud-master` 55, `SpringBlade` 33, `eladmin` 1 — and *is* handled natively by `06a1110`. `@Synchronized` and `@SneakyThrows` co-occur in 2 `testcontainers-java` files, but on different methods.)

### B. Supported-Feature Usage in Consumer Repos (for context)

| Feature | Repos | Files | Occs |
|---|---:|---:|---:|
| `@Data` | 13 | 444 | 478 |
| `@AllArgsConstructor` | 13 | 387 | 526 |
| `@Getter` | 13 | 213 | 318 |
| `@NoArgsConstructor` | 10 | 105 | 108 |
| `@Setter` | 10 | 78 | 113 |
| `@Builder` | 9 | 31 | 32 |
| `@Slf4j` | 7 | 257 | 257 |
| `@EqualsAndHashCode` | 6 | 120 | 126 |
| `AccessLevel` | 5 | 145 | 145 |
| `@SneakyThrows` | 5 | 62 | 112 |
| `@NonNull` | 5 | 39 | 108 |
| `@Value` | 5 | 27 | 29 |
| `@RequiredArgsConstructor` | 4 | 90 | 90 |
| `@ToString` | 4 | 25 | 25 |
| `@UtilityClass` | 3 | 71 | 71 |
| `@FieldDefaults` | 2 | 17 | 17 |
| `@Synchronized` | 2 | 3 | 7 |
| `@Accessors` (`chain = true`) | 2 | 3 | 3 |
| `@Getter(lazy = true)` | 1 | 12 | 13 |
| `@Cleanup` | 1 | 6 | 23 |
| `@With` | 1 | 2 | 6 |
| `@Builder.Default` | 1 | 1 | 3 |
| `@Singular` | 1 | 1 | 1 |
| `@ToString.Exclude` / `.Include` | 1 | 1 | 2 / 1 |

### C. Features Only Seen in `lombok`'s Own Test Fixtures (0 consumer repos)

From `lombok/test/transform/resource/*/before/*.java` (532 files):

| Missing Feature | Fixture Files |
|---|---:|
| `@SuperBuilder` | 42 |
| `@ExtensionMethod` | 17 |
| `@Builder(setterPrefix=...)` | 13 |
| `@Jacksonized` | 11 |
| `@Accessors(prefix=...)` | 9 |
| `@FieldNameConstants` (+ `.Exclude`/`.Include`) | 9 |
| `@Locked` (+ `.Read`/`.Write`) | 8 |
| `@WithBy` | 7 |
| `lombok.var` / `lombok.experimental.var` | 7 |
| `lombok.Lombok.sneakyThrow()` | 6 |
| `@Getter(onMethod=...)` / `@Setter(onMethod=..., onParam[_]=...)` | 5 / 3 |
| `@Builder.ObtainVia` | 4 |
| `@CustomLog` | 4 |
| `@Flogger` | 3 |
| `@XSlf4j` | 2 |
| `@StandardException` | 2 |
| `@Helper`, `@Tolerate` | 2 each |
| `@Accessors(makeFinal=...)` | 1 |
| `lombok.Lombok.preventNullAnalysis()` | 1 |

### D. `lombok.config` Keys Observed

| Key | Consumer Repos | `lombok` Fixture Files | Status in `06a1110` |
|---|---:|---:|---|
| `config.stopBubbling = true` | 0 | 6 | Allowed (`plain_config`) |
| `lombok.addLombokGeneratedAnnotation = true` | 0 | 0 | Allowed (`plain_config`) |
| `lombok.copyableAnnotations += ...` | 1 (`jdbi`) | 2 | Refused |
| `lombok.accessors.chain` | 0 | 2 | Refused |
| `lombok.accessors.prefix` (`=`, `+=`) | 0 | 4 | Refused |
| `lombok.accessors.flagUsage` | 0 | 1 | Refused |
| `lombok.addJavaxGeneratedAnnotation` | 0 | 2 | Refused |
| `lombok.addNullAnnotations` | 0 | 1 | Refused |
| `lombok.anyConstructor.addConstructorProperties` | 0 | 1 | Refused |
| `lombok.anyConstructor.suppressConstructorProperties` | 0 | 2 | Refused |
| `import` / `clear` directives | 0 | 1 | Refused |

## 4. Recommended Priorities

1. **Multi-version Lombok allowlist (`LOMBOKS`)**: verify and allowlist the BLAKE3 hashes of common `1.18.x` releases (`1.18.30`, `1.18.32`, `1.18.34`, `1.18.42`, `1.18.48`) — unlocks the majority of real consumer repos once annotation processing is active.
2. **`lombok.experimental.Wither`**: trivial alias of `@With` — immediately clears 45 files in `cyclops` (`val_round2`).
3. **`lombok.val`**: highest cross-repo missing feature (2 repos, 27 files, 101 occurrences across `cyclops` and `feign`).
4. **`@Delegate` (basic + `types`/`excludes`)**: clears 9 files in `testcontainers-java`.
5. **Small targeted additions**: `onMethod_` on `@Getter`/`@Setter` (2 files in `eladmin`), `lombok.copyableAnnotations` (1 config in `jdbi`), and adding `lombok.extern.jackson.Jacksonized` to `LOGS` so wildcard imports are always gated cleanly.
6. **Lower-priority (0 consumer repos in corpus)**: `@SuperBuilder`, `@ExtensionMethod`, `@Jacksonized` expansion, `@FieldNameConstants`, `@Locked`, `@WithBy`, `@StandardException`, `@CustomLog`, `@XSlf4j`, `@Flogger`.
