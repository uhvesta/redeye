# Annotation Processor Gating Audit (REDEYE 3B.2)

Audit target: commit `06a1110` (`fix/3b-lombok-processors`), covering `cli/processors.blood`, `cli/typed.blood`, `cli/router.blood`, `cli/flags.blood`, `cli/main.blood`, `cli/worker_loop.blood`, and `ap/`.

Method: read-only scan of 4,729 JARs across cached Maven artifacts and validation corpus repos (`META-INF/services/javax.annotation.processing.Processor`, `META-INF/services/com.sun.source.util.Plugin`, and multi-release `META-INF/versions/` variants), classfile inspection via `javap -v` and Python bytecode parsing (no JDK source), and exact simulation of `claims_of()` / `peek()` / `quiet_new()` / `quiet_code()` against the public `javax.annotation.processing.Processor` specification.

## 1. Corpus Scan Summary

- **JARs scanned:** 4,729 (137 unreadable)
- **Processor JARs found:** 38 (`META-INF/services/javax.annotation.processing.Processor`, 54 `(jar, processor)` pairs)
- **Plugin JARs found:** 0 (`META-INF/services/com.sun.source.util.Plugin`)
- **Multi-release service entries (`META-INF/versions/`):** 0
- **Source-level processor service files in corpus repos:** 26 (`META-INF/services/javax.annotation.processing.Processor` across MapStruct, Micronaut, Quarkus, Hibernate, AutoService, Spring Context Indexer, Picocli, JUnit Platform, Aeron, Maven, Zuul, Retrofit, JDBI, Pkl, EventBus, PermissionsDispatcher, Tinker, SafeParcel; 0 plugin service files)

### Per-processor `claims_of()` verdict at `source=21`

| Processor family | Version(s) | Processor class | Annotation / dynamic | `claims_of()` verdict | Reason / claims |
| --- | --- | --- | --- | --- | --- |
| AutoValue | `1.10` | `MemoizedValidator` | `@SupportedAnnotationTypes` | GATED | `com.google.auto.value.extension.memoized.Memoized` |
| AutoValue | `1.10` | `ToPrettyStringValidator` | `@SupportedAnnotationTypes` | GATED | `com.google.auto.value.extension.toprettystring.ToPrettyString` |
| AutoValue | `1.10` | `AutoValueBuilderProcessor` | `@SupportedAnnotationTypes` | GATED | `com.google.auto.value.AutoValue.Builder` |
| AutoValue | `1.10` | `AutoAnnotationProcessor` | `@SupportedAnnotationTypes` | REFUSED | declares `getSupportedOptions` |
| AutoValue | `1.10` | `AutoBuilderProcessor` | `@SupportedAnnotationTypes` | REFUSED | declares `getSupportedOptions` |
| AutoValue | `1.10` | `AutoOneOfProcessor` | `@SupportedAnnotationTypes` | REFUSED | declares `getSupportedOptions` |
| AutoValue | `1.10` | `AutoValueProcessor` | `@SupportedAnnotationTypes` | REFUSED | declares `init` (JAR refused as a whole in `processing()`) |
| Dagger | `2.51.1` | `ComponentProcessor` | dynamic (no annotation) | REFUSED | no `@SupportedAnnotationTypes` |
| Dagger Bootstrap | in-repo | `BootstrapProcessor` | dynamic (no annotation) | REFUSED | no `@SupportedAnnotationTypes` |
| Vavr Match | `1.0.0` | `PatternsProcessor` | overrides `getSupportedAnnotationTypes()` | REFUSED | no `@SupportedAnnotationTypes` |
| Log4j | `2.17.1` | `PluginProcessor` | `@SupportedAnnotationTypes("...plugins.*")` | GATED | `org.apache.logging.log4j.core.config.plugins.*` (only non-Lombok JAR that passes `processing()` end-to-end) |
| Log4j | `2.17.2`–`2.25.4` | `PluginProcessor` | `@SupportedAnnotationTypes` | REFUSED | declares `<clinit>` |
| Log4j | `2.26.1` | `PluginProcessor` | `@SupportedAnnotationTypes("...Plugin")` | REFUSED | declares `init` |
| Log4j | `2.25.1`–`2.26.1` | `GraalVmProcessor` | `@SupportedAnnotationTypes` (11 exact) | REFUSED | declares `init` |
| Sisu (Eclipse) | `0.0.0.M5`–`0.3.5`, `pax-url-aether 2.6.17` | `SisuIndexAPT6` | dynamic (`qualifiers` option -> `*` or specific) | REFUSED | no `@SupportedAnnotationTypes` |
| Sisu (Sonatype) | `2.3.0` | `SisuIndexAPT6` | overrides `getSupportedAnnotationTypes()` | REFUSED | no `@SupportedAnnotationTypes` |
| Immutables | `2.12.1` | `ProxyProcessor` | delegating proxy (no annotation) | REFUSED | no `@SupportedAnnotationTypes` |
| JBoss Logging | `1.2.0.Final` | `LoggingToolsProcessor` | `@SupportedAnnotationTypes("*")` | REFUSED | declares `init` |
| JBoss Logging | `3.0.4.Final` | `LoggingToolsProcessor` | dynamic (no annotation) | REFUSED | no `@SupportedAnnotationTypes` |
| JMH | `1.9.3` | `BenchmarkProcessor` | `@SupportedAnnotationTypes("*")` | REFUSED | `BenchmarkGenerator.class` not in JAR (`ctor not quiet`) |
| JMH | `1.13`–`1.37` | `BenchmarkProcessor` | `@SupportedAnnotationTypes("org.openjdk.jmh.annotations.*")` | REFUSED | `BenchmarkGenerator.class` not in JAR (`ctor not quiet`) |
| Lombok | `1.18.30`, `1.18.32`, `1.18.34`, `1.18.36`, `1.18.42`, `1.18.48` | `AnnotationProcessor` / `ClaimingProcessor` | dynamic / `lombok.*` | REFUSED in `processing()` | BLAKE3 digest mismatch (`LOMBOKS` pins only `1.18.38`, not present in cache) |
| Spring Boot Config | `1.5.6.RELEASE` | `ConfigurationMetadataAnnotationProcessor` | `@SupportedAnnotationTypes("*")` | REFUSED | declares `init` |
| Spring Boot Config | `3.3.0`, `4.0.2` | `ConfigurationMetadataAnnotationProcessor` | `@SupportedAnnotationTypes` (9–10 exact) | REFUSED | declares `getSupportedOptions` |

Note on `log4j-core-2.17.1.jar`: `javap -v` confirms `PluginProcessor` extends `AbstractProcessor`, has no `<clinit>`, no `init`, no `getSupportedOptions`, `getSupportedSourceVersion()` is `invokestatic SourceVersion.latest(); areturn`, and `<init>()` only instantiates `PluginCache`, whose `<init>()` only instantiates `java.util.TreeMap`. None of the 15 annotations under `org/apache/logging/log4j/core/config/plugins/` in `log4j-core-2.17.1.jar` are `@Repeatable` or `@Inherited`.

## 2. Verification Against Edge Cases

| Edge case | Current behavior (`06a1110`) | Safe? |
| --- | --- | --- |
| Wildcard `*` | Refused immediately at `cli/processors.blood:197` | Yes |
| Module-qualified pattern (`mod/pkg.Anno`, `mod/*`, `mod/pkg.*`) | Module prefix stripped at `cli/processors.blood:195-196` (conservative) | Yes |
| Package wildcard `pkg.*` | Refuses for `java.*`/`javax.*`/`jdk.*`, any unit in `pkg` or `pkg.*`, and any classpath annotation in `pkg/` that is `@Inherited` or mentioned by simple name (`cli/processors.blood:199-212, 233-242`) | Partial (see findings F1, F3, F4) |
| Meta-annotations | Not matched unless the sub-annotation itself is in `s.units` (matches `javax.annotation.processing.Processor` spec: only annotations present on root elements match) | Yes |
| `package-info.java` | Indexed as a normal unit in `s.units`; `langserve` parses package annotations (`@Anno package p;`) and `s.mentions` checks identifiers | Yes |
| Repeating annotations (`@Repeatable(Container.class)`) | Only checks `s.mentions(i, "Container")` and `@Inherited`; does **not** detect `@Repeatable` on classpath annotations targeting `Container` | **No (F1)** |
| Inherited annotations (`@Inherited`) | Conservatively refuses whenever a claimed annotation (or one in `pkg.*`) on the classpath carries `Ljava/lang/annotation/Inherited;` (`cli/processors.blood:222, 237`) | Partial (see F3 for MR-JARs) |
| Empty `getSupportedAnnotationTypes()` (`@SupportedAnnotationTypes({})`) | Returns `Ok([])`; `process()` is never invoked on empty claims per spec | Minor parity gap (F6) |
| Dynamic processors (`Processor` methods instead of annotations) | Refused: requires `@SupportedAnnotationTypes`, rejects declared `getSupportedAnnotationTypes`/`getSupportedOptions`/`init`/`<clinit>`, requires `super == AbstractProcessor` | Yes |
| Unicode escapes in identifiers (`\uXXXX`) | Lexes any unit containing `\u` and refuses if any `T_IDENT` contains `\` (`cli/processors.blood:188-192`) | Yes |
| Auto-start javac plugins (`com.sun.source.util.Plugin`) | `plugins_in` refuses any service class (or superclass up to 16 hops) declaring `autoStart` (`cli/processors.blood:246-267`) | Yes |
| Processor options (`-Akey=val`) | Not in `harmless()` (`cli/typed.blood:84-91`), so any `-A` flag forces javac fallback | Yes |
| JDK 23+ implicit discovery vs `-proc:full` | `processors_run()` (`cli/typed.blood:155-158`) skips implicit classpath discovery on JDK 23+ unless `-proc:full`, `-processor`, `-processorpath`, or `-proc:only` is passed | Yes |

## 3. False-Skip Risks & Parity Findings

All findings below are in `cli/` or `ap/helper_java.blood` (none are bugs in `redeye.ap` gating):

### F1 (High — False-Skip): `@Repeatable` container annotations not checked
- **Where:** `cli/processors.blood:213-227` and `cli/processors.blood:233-242`
- **Mechanism:** If a processor claims a container annotation `pkg.Container`, and a source file writes `@Item("a") @Item("b")` where `@Item` is annotated with `@Repeatable(Container.class)`, the source file never mentions `Container`. `s.mentions(i, "Container")` returns `false`, so the processor is falsely skipped even though javac synthesizes `@Container({@Item("a"), @Item("b")})` and invokes the processor.
- **Evidence in cached JARs:** 7 `@Repeatable` annotation pairs exist in AP-related cached JARs (e.g., `org.jboss.logging.annotations.Field` -> `Fields`, `org.jboss.logging.annotations.Property` -> `Properties`, `ConditionalOnProperty` -> `ConditionalOnProperties`, `SetTestProperty` -> `SetTestProperties`).
- **Recommended fix:** When scanning classpath JARs in `claimed_in()` / `carried()`, check whether any annotation class carries `Ljava/lang/annotation/Repeatable;` whose `value` class descriptor names the claimed annotation (or falls under `pkg.*`), and refuse if the repeatable annotation's simple name is mentioned in any source unit.

### F2 (Medium — False-Skip): JDK `sun.*` and `com.sun.*` prefixes omitted from `jdk` check
- **Where:** `cli/processors.blood:198`
- **Mechanism:** `let jdk = c.starts_with("java.") || c.starts_with("javax.") || c.starts_with("jdk.")` omits `sun.` and `com.sun.`. A processor claiming `sun.*` or `com.sun.*` would only check `s.units` and classpath JARs rather than refusing as JDK-owned annotations.
- **Recommended fix:** Include `c.starts_with("sun.") || c.starts_with("com.sun.")` in `jdk`.

### F3 (Low — False-Skip): Multi-release JAR entries (`META-INF/versions/<N>/...`) not inspected
- **Where:** `cli/processors.blood:205, 221, 248` and `cli/typed.blood:182`
- **Mechanism:** `zip_list` / `zip_read` inspect only root JAR paths, not `META-INF/versions/<N>/...`. If a multi-release JAR added `@Inherited`, `@Repeatable`, a processor service file, or a plugin service file only in a versioned directory, gating would miss it.
- **Corpus observation:** 0 of 4,729 cached JARs currently have `META-INF/versions/*/META-INF/services/` processor or plugin entries.
- **Recommended fix:** Refuse or also check `META-INF/versions/` when a JAR declares `Multi-Release: true` in `META-INF/MANIFEST.MF`.

### F4 (Low — False-Skip): `ACC_PUBLIC` / `ACC_ABSTRACT` / `ACC_INTERFACE` not checked on processor class or `<init>()V`
- **Where:** `cli/processors.blood:103, 168-170`
- **Mechanism:** `claims_of()` and `quiet_new()` do not verify that the processor class has `ACC_PUBLIC` and lacks `ACC_ABSTRACT` / `ACC_INTERFACE`, nor that its `<init>()V` constructor has `ACC_PUBLIC`. A misconfigured service entry that fails `ServiceLoader` instantiation in javac would be silently skipped if it otherwise passed `claims_of()`.
- **Corpus observation:** All 54 scanned real `(jar, processor)` pairs have `pub=True`, `abs=False`, `ctor_pub=True`.
- **Recommended fix:** Check `(k.flags & 0x0001) != 0 && (k.flags & 0x0600) == 0` and verify `<init>()V` has `ACC_PUBLIC`.

### F5 (Low — False-Skip): Superinterface `<clinit>` with default methods (JVMS §5.5)
- **Where:** `cli/processors.blood:93-105`
- **Mechanism:** `quiet_new()` checks `<clinit>` on the processor class, its non-`AbstractProcessor` superclasses, and classes constructed via `new`, but does not inspect superinterfaces declaring default methods (whose `<clinit>` executes during class initialization per JVMS §5.5).
- **Recommended fix:** When inspecting a class in `quiet_new()`, reject if it has any superinterfaces beyond `javax/annotation/processing/Processor` (or recursively check superinterfaces with non-abstract, non-static methods).

### F6 (Low — Parity): JDK 21/22 implicit-processor note skipped when `claims.len() == 0`
- **Where:** `cli/typed.blood:912`
- **Mechanism:** `if (found.lombok || found.claims.len() > 0) && version < 23u16 && !opts.proc_full && ...` does not fire for a discovered processor on the classpath with `@SupportedAnnotationTypes({})` (0 claims), even though javac 21/22 emits the implicit-processor warning/note for any discovered processor.
- **Recommended fix:** Track a `found_any: bool` field on `Processing` so JDK 21/22 refusal triggers even when `claims.len() == 0`.

### F7 (Low — Hygiene): `getSupportedSourceVersion` descriptor not verified & empty claim string
- **Where:** `cli/processors.blood:153` and `cli/processors.blood:213-214`
- **Mechanism:** Line 153 checks `m.name == "getSupportedSourceVersion"` without checking `m.desc == "()Ljavax/lang/model/SourceVersion;"`. Line 213-214 does not guard against an empty string `""` in `@SupportedAnnotationTypes({""})`.

### F8 (Low — Helper JVM): `--processor-module-path` missing from `resolveArgsForCwd` and unconditional `mkdirs()` for `-s`
- **Where:** `ap/helper_java.blood:135, 155, 170-175`
- **Mechanism:** `--processor-module-path` and `--processor-module-path=` are not listed in `isPathListOpt()` / `resolveArgsForCwd()` (currently masked because `typed_options_refused` refuses `opts.module_path.len() > 0`, and javac fallback handles the raw flag, though `--processor-module-path=rel` is not resolved relative to `cwd`). Additionally, line 155 calls `new File(resolved).mkdirs()` for `-s` even though javac reports an error if `-s` does not exist when processors run (masked when `cli/typed.blood:916` checks `Fs.exists` first).

## 4. Actions Taken

- No edits to `cli/main.blood`, `cli/typed.blood`, `cli/processors.blood`, or `ap/` production code (all real-world non-Lombok processors scanned are safely handled except the theoretical `@Repeatable`/edge-case gaps documented above in `cli/`).
- Added pure unit tests in `ap/ap_gating_tests.blood` covering `processor_cp_key` invalidation for real processor JAR families/versions, `ApRequest` binary round-trips for discovery and multi-processor configurations, `javac` fallback request preservation of `-proc:full`/`-proc:only`/`-proc:none`/`-processorpath`/`-processor`/`-A`/`-Xplugin:` flags, and `redeye_helper_java_source()` flag-forwarding invariants.
