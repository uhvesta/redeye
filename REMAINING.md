# Redeye — Status & Remaining Work

This document tracks what `redeye` currently verifies end-to-end and what remains before `redeye` can replace `javac` across arbitrary large Java codebases (Guava, JUnit 5, Bazel itself, Gradle/Maven multi-module builds).

---

## 1. Current Verified Baseline (`main` @ `aaa98fa`)

- **Shared Frontend:** Depends directly on `langserve`'s `java_frontend` (`uhvesta/langserve` @ `8cdbf9ee`), giving Tier 1 (`Hottest`) real JLS semantic diagnostics (type mismatches, overloads, DA/DU, checked exceptions, sealed switches) without duplicating a 21k-LOC frontend.
- **Native Tests:** `97/97` passing (`blood check --all-errors`, `blood test --timeout 30`, `blood build redeye.main`).
- **JDK 24 Differential Oracle (`tools/oracle.py`):** **30/30 PASS** on **Tier 1 (`Hottest`, zero JVM)** against JDK 24 `javac` + `javap -v` + `java` execution (including `invokedynamic` `LambdaMetafactory`, records, sealed classes, `switch` patterns/`when`/`yield`, runtime annotations + `AnnotationDefault`, generic `Signature`, `InnerClasses`/`NestHost`/`NestMembers`, `Outer.this`, `T.class`/`int.class`, `multianewarray`, single-eval compound array/field assignments, and JDK `.jmod`/`ct.sym` collections).
- **Bazel 9.4.0 Persistent Worker (`tools/test_bazel_worker.py`):** `[self-test]`, `[worker-e2e]` (incremental, `.jar`/`.ijar`/`.jdeps`, multiplex cancel, helper JVM fallback), and real `bazel test //...` (`StreamWorkerDemo` executing natively) **ALL PASS**.
- **7 Real OSS Java Repos (`tools/oss_compile_test.py`) — 7/7 Tier 1 (`Hottest`) PASS (`javap -v` 0 errors, `.ijar` verified):**

| Project | Java → `.class` | Cold `javac` | Warm `javac` | `redeye` Worker | vs Cold | vs Warm | Tier |
|---|---:|---:|---:|---:|---:|---:|---|
| `re2j` | 19 → 44 | 695.0 ms | 706.0 ms | **41.1 ms** | 16.89× | 17.16× | Hottest |
| `JSON-java` | 26 → 29 | 785.8 ms | 275.5 ms | **56.4 ms** | 13.93× | 4.88× | Hottest |
| `commons-cli` | 36 → 47 | 807.2 ms | 263.7 ms | **46.2 ms** | 17.48× | 5.71× | Hottest |
| `jackson-annotations` | 49 → 75 | 662.7 ms | 129.9 ms | **31.1 ms** | 21.33× | 4.18× | Hottest |
| `FastCSV` | 47 → 62 | 782.2 ms | 202.6 ms | **45.8 ms** | 17.09× | 4.43× | Hottest |
| `commons-codec` | 90 → 132 | 1,250.6 ms | 421.7 ms | **163.2 ms** | 7.66× | 2.58× | Hottest |
| `guava-failureaccess` | 2 → 2 | 350.1 ms | 17.3 ms | **1.6 ms** | 214.98× | 10.61× | Hottest |
| **TOTAL** | **269 → 391** | **5,333.6 ms** | **2,016.6 ms** | **385.4 ms** | **13.84×** | **5.23×** | **7/7 T1** |

---

## 2. What Is Left

### A. Runtime Test-Suite Parity on OSS Repos (High Priority)
- Currently `tools/oss_compile_test.py` validates **compilation, `javap -v` structural verification, and `.ijar` generation**, NOT executing each OSS repo's JUnit test suite against `redeye`-compiled `.class` files.
- **Next step:** Run the actual upstream unit tests of `re2j`, `JSON-java`, `commons-cli`, `jackson-annotations`, `FastCSV`, and `commons-codec` using `redeye`-compiled bytecode on JDK 24, and distill every runtime/verifier deviation into a Pure cached native test in `emit/emit_tests.blood` + an oracle fixture.
- **Expand OSS corpus** to larger, harder repos: **Gson**, **SLF4J**, **JUnit 5 (`junit-jupiter-api`)**, **Guava (`guava/src`)**, and real **Bazel** Java targets.

### B. Full Bytecode Emitter & Frontend Unification (High Priority)
1. **Lower directly from `java_frontend`'s `JTree` / resolved types (replace `emit/jparse.blood`):**
   - Right now `cli/main.blood` calls `java_frontend` for JLS error checking, while `emit/bytecode.blood` still parses a second time with `emit/jparse.blood`.
   - Unifying `emit/bytecode.blood` to consume `java_frontend`'s already-parsed `JTree` + resolved `JPool` types will eliminate duplicate parsing (~2× faster frontend) and unlock full JLS type inference for bytecode emission.
2. **Missing / partial Java 8–25 bytecode constructs:**
   - **Full generic type inference & bridge methods:** Synthetic `ACC_BRIDGE | ACC_SYNTHETIC` methods for covariant overrides and generic superclass/interface method erasure (required for downstream `javac` and runtime polymorphism in Guava/Jackson/JUnit).
   - **Effectively-final local variable capture** in lambdas (`invokedynamic` with captured args) and anonymous/local classes (`val$x` synthetic fields + constructor params).
   - **Anonymous & local class emission** inside method bodies (with `EnclosingMethod` attribute, `Outer.this`, and captured locals).
   - **Full `invokedynamic` coverage:** `StringConcatFactory.makeConcatWithConstants` for Java 9+ string concatenation, `ObjectMethods.bootstrap` for `record` `equals`/`hashCode`/`toString`, `SwitchBootstraps.typeSwitch` for complex pattern switches, and intersection-type / serializable lambdas (`altMetafactory`).
   - **Annotations completeness:** `RuntimeInvisibleAnnotations`, `RuntimeVisibleParameterAnnotations`, `RuntimeInvisibleParameterAnnotations`, repeatable annotation container wrapping, and `TYPE_USE` annotations (`RuntimeVisibleTypeAnnotations`).
   - **Java modules (`module-info.java`)** → `module-info.class` (`Module`, `ModulePackages`, `ModuleMainClass` attributes).
   - **StackMapTable edge cases:** Complex exception handler merges, uninitialized `new` objects across branches, and `jsr`/wide-offset branch promotion (`goto_w`) for very large methods (>32 KB bytecode).
   - **Exact `.class` count parity:** Notice `commons-codec` currently emits 132 `.class` files vs 135 from `javac` (and `FastCSV` 62 vs 69, `re2j` 44 vs 47) — mostly anonymous inner classes and synthetic enum-switch `$SwitchMap` helper classes.

### C. Build-System & Toolchain Integration (Medium Priority)
1. **Bazel `JavaToolchain` drop-in (`--experimental_java_classpath`, `JavaBuilder` protocol):**
   - Full Bazel `JavaBuilder` CLI flag parity (`--output`, `--native_header_output`, `--output_deps_proto`, `--strict_java_deps`, `--reduce_classpath_mode`, `--source_jars`, `@params` files, `--javacopts`).
   - Real `JavaInfo` / `java_toolchain` override so any Bazel repo (including Bazel itself) can compile with `--extra_toolchains=//bazel:redeye_toolchain` without custom Starlark rules.
2. **Gradle & Maven integration:**
   - Gradle `JavaCompile` compiler-fork / `ToolProvider` / daemon shim and Maven `plexus-compiler` plugin adapter so Gradle/Maven builds can opt into `redeye` directly.
3. **Annotation Processors & Compiler Plugins (Tiers 2 & 3):**
   - Native Tier 2 (`Hot`) processors for Lombok (`@Getter`/`@Setter`/`@Builder`/`@Data`/`@Value`/`@Slf4j`) and ErrorProne checks wired into real OSS targets that use them.
   - Tier 3 (`Hotish`) warm helper JVM AP path: shared-memory (`mmap`) + Unix socket IPC (replacing JSON-over-pipes) for ~5–10 µs round-trips when running arbitrary third-party JSR-269 processors (Dagger, AutoValue, MapStruct, Immutables).

### D. Performance Headroom (Medium Priority)
- **`commons-codec` (`163.2 ms`, 2.58× vs warm `javac`):** Largest repo in the current suite (90 files, 132 classes) is still ~2.6× vs warm `javac` while the smaller repos are 4.2×–17×. Profiling `commons-codec` (parallel per-file parse/emit across threads via `std.tasks.Tasks`, reducing string/vec allocations in `emit/bytecode.blood`, and skipping duplicate `jparse` once unified with `java_frontend`) should push 90–500+ file targets to **8×–15× vs warm `javac`**.
- **Intra-target incremental rebuilds (`TargetCache`):** Wire fine-grained ABI-hash invalidation into Bazel's persistent worker so editing 1 method body in a 500-file `java_library` only recompiles that single `.java` file (<5 ms).
- **Single-shot CLI startup:** Currently `cli/main.blood` still opens JDK `.jmod`s on every cold invocation (~30–60 ms); a lightweight background daemon (or mmap'd pre-indexed JDK symbol cache) can bring cold CLI invocations down to <10 ms as well.
