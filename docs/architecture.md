# Redeye Architecture

`redeye` is a native Blood compiler for Java 8–25 that targets byte-for-byte `.class` equality with `javac` while avoiding JVM startup whenever possible. It reuses [`langserve`](https://github.com/uhvesta/langserve) for parsing, name resolution, typechecking, and diagnostics, and keeps all bytecode lowering inside `redeye`.

---

## 1. Workspace Layout

The Blood workspace (`workspace.blood`) is organized into the following packages:

| Package | Role | Key Dependencies |
| --- | --- | --- |
| `classfile` | JVM `.class` binary reader/writer, constant pool, `StackMapTable`, attributes, opcodes, JDK metadata, `.jar` and header-jar (`ijar`) writers. | _(none)_ |
| `gen` | Typed JVM bytecode generator that lowers `langserve`'s attributed Java tree (`JAttr`) into `.class` bytes. Refuses any construct it is uncertain about with a reason. | `redeye.classfile`, `langserve` |
| `ir` | Java desugaring definitions and partial built-in native transforms for Lombok annotations and Error Prone / NullAway static checks. | `redeye.classfile` |
| `ap` | Warm helper JVM bridge (`live.blood`, `pool.blood`, `shm.blood`, `helper_java.blood`) for standard `javax.annotation.processing` and `javac` fallback. Uses mmap/shared-memory framing (`REDA` header, `u32` handle table) and daemon lifecycle management (idle GC/exit, recycle thresholds). | `redeye.classfile` |
| `worker` | Bazel JavaBuilder protobuf persistent worker protocol (`proto.blood`), `.jdeps` emitter, and AST-incremental target cache (`target_cache.blood`). | `redeye.classfile`, `redeye.ap` |
| `cli` | Entry point (`redeye.main`), flag/`@argfile` parsing, 4-tier fast-path router (`router.blood`), typed compilation driver (`typed.blood`), Turbine-style header stripping (`strip_class_to_header`), and persistent worker loop (`worker_loop.blood`). | `redeye.classfile`, `redeye.gen`, `redeye.ap`, `redeye.worker`, `langserve`, `java_frontend` |

> **Legacy `emit` package:** The old untyped emitter package (`emit/`) is still listed in `workspace.blood` on this branch, and only `cli/` still references it (`worker/` no longer depends on or references `redeye.emit`), but it is superseded by `gen/` and **removed on `fix/3g-emit-cleanup`**. New code should target `gen/`.

Additional top-level directories:
- `bazel/`: Bazel integration (`MODULE.bazel`, `BUILD.bazel`, `redeye_rules.bzl`).
- `tools/`: Verification and benchmarking harnesses (`parity.py`, `oracle.py`, `ClassParity.java`, `corpus/`, `harness/`, `parity_cases/`, `fixtures/`).

---

## 2. The 4-Tier Fast-Path Router

`cli/router.blood` classifies every invocation into one of four tiers based on `-Xplugin:`, `-proc:*`, `-processor`, and `-processorpath`:

| Tier | Intended Execution Path | JVM Started? | Trigger |
| --- | --- | --- | --- |
| **`Hottest`** | Pure native `redeye` (`langserve` + `redeye.gen`) | No (unless a file or target is refused and falls back to `javac`) | No annotation processors (or `-proc:none`) and no `-Xplugin:` flags. |
| **`Hot`** | Pure native `redeye` + built-in native Lombok / Error Prone transforms | No (intended) | Only natively recognized Lombok processors (`lombok.*` / Lombok jars) and/or `ErrorProne` plugins. |
| **`Hotish`** | Native `redeye` + warm helper JVM over mmap | Yes (warm helper) | Non-Lombok `javax.annotation.processing` processors or non-native `-processorpath` discovery. |
| **`Normal`** | Warm helper JVM running in-process `javac` | Yes (warm helper) | Exotic `-Xplugin:` flags that rely on private `com.sun.tools.javac` AST APIs, or fallback targets. |

### Current Dispatch Behavior (`cli/main.blood`)

- **`Hottest`** invokes `compile_request` in `cli/typed.blood`. If every file succeeds natively, zero JVMs are started. If only a subset of files are refused, `redeye` emits the native classes into a temporary jar and invokes the warm helper JVM (`javac`) only for the refused files plus their required source dependencies (`files_above`); if the whole target or an unsupported flag/option is refused, the entire request falls back to `Normal`.
- **`Hot`** currently forwards to `Normal` (`compile_via_helper`) because the native Lombok and Error Prone implementations in `ir/native_plugins.blood` cover only a subset of real-world behavior.
- **`Hotish`** and **`Normal`** both invoke `compile_via_helper` to run inside the warm helper JVM.

---

## 3. Delegation to `langserve` (Single Source of Truth for Typing)

`redeye` strictly separates frontend semantics from bytecode emission:

```mermaid
flowchart LR
    Src["Java sources + classpath jars"] --> Keep["cli/typed.blood: TypedKeep"]
    Keep --> LS["langserve: Workspace / Q.check / JAttr"]
    LS -->|"D_ERROR or missing/broken syntax"| Refuse["Refuse -> javac fallback"]
    LS -->|"Unloaded class Want list"| Load["Load jars/JDK layer & re-run round"]
    Load --> LS
    LS -->|"Attributed tree (no errors)"| Gen["redeye.gen: Gen.file"]
    Gen -->|"Certain"| Out[".class / .jar / ijar / .jdeps"]
    Gen -->|"Uncertain (why)"| Refuse
```

Key rules enforced by `cli/typed.blood` and `gen/gen.blood`:

1. **Never duplicate typechecking.** Type checking, overload resolution, inference, and source errors belong exclusively to `langserve`. `redeye.gen` only lowers the attributed tree produced by `langserve` into JVM bytecode.
2. **Demand-driven class loading.** During `Target.compile`, `TypedKeep` retains the opened JDK layer, a shared `langserve.JarShelf`, and per-target `langserve.Workspace` state across requests. When `q.check(d)` or `Gen.file(...)` emits `Want` entries for unloaded classes, `redeye` loads them and retries (up to 64 rounds).
3. **Conservative refusal.** Any option not yet verified against `javac` (`typed_options_refused`), source/file constraint (`typed_files_refused`), syntax hole, `D_ERROR` diagnostic from `langserve`, or lowering uncertainty in `redeye.gen` causes a refusal with a human-readable reason. Refusing a file costs compile time; emitting wrong bytecode is a release-blocking bug.
4. **Partial fallback with exact source closure.** When a multi-file target produces `.Partly`, `redeye` computes `redeye.gen.files_above` for each refused file and passes only those files and their source dependencies to `javac`, with the natively compiled classes placed ahead on `javac`'s classpath.
5. **Incremental reuse.** Within a persistent worker, `TypedKeep` caches per-file `Shape` summaries and generated `.class` bytes, patching only edited sources and recompiling only files reachable from changed shapes.

---

## 4. Clean-Room Rule

No code, algorithms, or text in `redeye` may be copied or derived from `javac`'s source code, which is GPL-licensed.

Allowed inputs are strictly:
- Public specifications (JLS and JVMS).
- `javap` output and compiled `.class` files.
- Black-box differential experiments against `javac`.

Additional hygiene rules:
- **Never test with the JDK's own sources** (they are GPL).
- Before adding a reduced regression case from an external repository to `tools/`, verify that the repository's license allows it; otherwise write a minimal case from scratch.

---

## 5. Proving Byte-Equality with `javac`

`redeye` validates correctness with layered differential harnesses, ordered from fast unit/case checks to large real-world corpora. A guiding rule applies to every harness: **a file compiled by `javac` via fallback is not evidence about `redeye`.** Every report separates native results from fallbacks.

### `tools/parity.py` (Targeted Matrix Across Releases & Modes)

Runs every case in `tools/parity_cases/` (feature groups `java8_*` through `java25` and negative groups `neg_*`) across Java releases 8–25 in both `cli` and `worker` modes:

- **Fallback detection:** Supplies a stub `java` inside `JAVA_HOME` that returns `PARITY-FALLBACK-TO-JAVAC`. Any invocation that touches the helper JVM is classified as `fallback` and never counted as a native pass.
- **Checks performed:** Accept/reject verdict, first error line, `ClassParity.java` (using `java.lang.classfile` verification, HotSpot linking, member/flag/attribute comparison, and instruction/line-number equality), and `main` stdout/exit behavior.
- **Verdict hierarchy:** `crash`, `false-accept`, `false-reject`, `bad-bytecode`, `wrong-output`, `wrong-line`, `wrong-shape`.
- **Unverified releases:** If no matching JDK is installed for a target release, those results are labeled `UNVERIFIED` and excluded from pass/fail counts.

### `tools/oracle.py` (Differential Oracle on Curated Fixtures)

Compares `redeye` against JDK 24 `javac` on single-file and multi-file fixtures under `tools/fixtures/`:

- Compiles with both `javac` and `redeye`, verifies bytecode, and runs programs with a `main` entry point.
- Clusters deviations into `PASS`, `COMPILE_FAIL`, `VERIFY_ERROR`, `RUNTIME_DIFF`, and `CRASH` so root causes stand out quickly.

### `tools/corpus/` (Byte-for-Byte Equality on Open-Source Repositories)

Measures exact SHA-1 equality of every generated `.class` file against `javac` reference builds on real projects:

- **`corpus.py`:** Four subcommands driven by `REDEYE_WORK` and `JAVA_HOME`:
  - `sync`: Clones or updates repositories from a manifest TSV at pinned revisions.
  - `cp`: Builds a deduplicated classpath file from local Maven/Gradle caches.
  - `ref`: Generates resumable `javac` reference `.class` trees (the largest compilable set of main sources per repo).
  - `rd`: Runs `redeye` against every reference, parses `[redeye] tier=...` traces, compares SHA-1 hashes of every `.class` file, and reports `Hottest` vs. mixed (`Hottest+Normal`) vs. `Normal` counts, native/fallback file totals, differing classes, and extra classes.
- **Manifests & baselines:**
  - `repos.tsv`: 185 open-source repositories.
  - `val_round1.tsv` & `val_round2.tsv`: Validation cohorts (10 repositories each).
  - `results.tsv`: Recorded historical corpus measurements (date, revisions, platform, JDK, tier counts, diffs).
- **`pq.sh`:** Runs a target executable against corpus repos (and Dialogflow when present) to measure instruction counts (via `perf` when available), CPU seconds, peak RSS, and `.class` byte equality.
- **`gcj/`:** Multi-module harness that compiles Google Cloud Java / Dialogflow modules in dependency order, generates `javac` references, runs `redeye`, and compares `.class` outputs byte-for-byte.

For incremental worker correctness, `tools/harness/incfuzz.py` and `tools/harness/incbench.py` complement the corpus by comparing incremental rebuilds after random edits against clean builds.
