# Annotation Processor Gating & Two-Phase Execution Plan (REDEYE §3B.2)

Plan date: 2027-01-01. Base branch: `work/merge` (`c483b53`).

`REMAINING.md` §3B.2 asks for two distinct capabilities:

> Processors: run them only if the sources use an annotation they support; let the JVM run only the processors and compile natively after.

Read-only inspection of `origin/wip/processors`, all `fix/3b2-*` branches, `fix/3e-ap-bugs-fix` (`8b28385`), `fix/3f-ap-helper-opts-fix` (`31261b4`), `fix/3f-cli-diag-implicit-fixes` (`a05805d`), and Wave 2/3 integration branches shows:

1. **Half A (annotation processor gating)** is already implemented, audited against 4,729 corpus JARs, tightened for findings F1/F2/F4/F7/F8, and unit-tested on `fix/3b2-ap-gating-tests` (`ba5d46a`). Do **not** port directly from `origin/wip/processors` (`fe26b1d`), which is 26 commits behind `work/merge` and conflicts in 5 files.
2. **Half B (AP-only JVM execution followed by native compilation)** is **not implemented** on `origin/wip/processors` or any `fix/3b2-*` branch. Only wire-level framing (`OP_RUN_AP`, `GeneratedSource`) exists in `ap/shm.blood`; the helper JVM currently routes `OP_RUN_AP` to the same full-compilation fallback handler as normal JDK compiler fallback.
3. **New convergence risk outside `fix/merge-plan-refresh` (`a00559c`):** `fix/3b2-ap-gating-tests` (`ba5d46a`), `fix/3f-ap-helper-opts-fix` (`31261b4`), and `fix/3f-cli-diag-implicit-fixes` (`a05805d`) are not yet scheduled in `docs/merge-plan.md`, and `31261b4` introduces a direct merge conflict in `ap/helper_java.blood` against both `fix/3b2-ap-gating-*` and `fix/3c3d-flags-fixes` (including a semantic regression on F8's `-s` `mkdirs()` fix).

---

## 1. Branch Lineage, Exact Commits, and Files

### 1.1 Inventory

| Branch | Tip | Base (merge-base w/ `work/merge`) | Ahead / Behind | Files vs base | Role |
|---|---|---|---:|---:|---|
| `origin/wip/processors` | `fe26b1d` | `b154208` | +1 / -26 | 15 | Original unfinished WIP (`wip: processors are run only when the sources use their annotations`); **superseded** |
| `fix/3b-lombok-processors` | `06a1110` | `3a1420a` | +1 / -1 | 13 | Clean port of `wip/lombok` (`3aed31a`) + `wip/processors` (`fe26b1d`) onto `3a1420a` with safety guards |
| `fix/3b2-ap-gating-audit` | `426a130` | `3a1420a` | +2 / -1 | 15 | Adds corpus audit doc + `ap/ap_gating_tests.blood` on top of `06a1110` |
| `fix/3b2-ap-gating-fixes` | `92fbe07` | `3a1420a` | +3 / -1 | 16 | Tightens AP gating for F1/F2/F4/F7/F8 on top of `426a130` |
| `fix/3b2-ap-gating-tests` | `ba5d46a` | `3a1420a` | +4 / -1 | 17 | Adds 12 pure edge-case tests in `cli/ap_gating_edge_tests.blood` on top of `92fbe07` (**latest §3B.2 tip**) |
| `fix/3b1-lombok-fixes` | `8e9de3c` | `3a1420a` | +3 / -1 | 14 | Sibling of `3b2-*` on `06a1110`; `@Wither`, `@Jacksonized`, 5-entry Lombok BLAKE3 allowlist (1.18.34–1.18.48) |
| `fix/3e-ap-bugs-fix` | `8b28385` | `c483b53` | +1 / -0 | 3 | Helper JVM protocol hardening, `synchronized getOrCreateLoader`, arch-digit-safe JVM version parsing, frame decoding check |
| `fix/3f-ap-helper-opts-fix` | `31261b4` | `c483b53` | +2 / -0 | 4 | Built on `8b28385`; JDK 8–25 option classification and `--opt=val` / module / `--system` resolution in `ap/helper_java.blood` |
| `fix/3f-cli-diag-implicit-fixes` | `a05805d` | `c483b53` | +1 / -0 | 5 | `combine_helper_output()` in `ap/live.blood`, `is_valid_diag_limit()` in `cli/typed.blood`, `docs/cli-diag-audit.md`, 2 pure test files |
| `fix/3c3d-flags-fixes` | `cf18a5a` | `3a1420a` | +3 / -1 | 20 | Wave RD-3B flags/charsets/paths/JNI headers; refactors `ap/helper_java.blood` and adds `jvm: Vec<str>` param in `ap/live.blood` |
| `fix/3c-paths-edge-tests` | `fbb775c` | `3a1420a` | +2 / -1 | 19 | Sibling of `3c3d-flags-fixes`; shares the same `ap/helper_java.blood` and `ap/live.blood` edits |
| `fix/3c4-lint-paths` | `e04e9e6` | `c483b53` | +1 / -0 | 7 | Wave RD-3B `-Xlint`/`-Werror` and module-path wiring (`cli/typed.blood` `harmless()` and `TypedOutcome`) |
| `fix/merge-plan-refresh` | `a00559c` | `c483b53` | +1 / -0 | 1 | Refreshed Wave 2 + Wave 3 merge plan (`docs/merge-plan.md`); predates `ba5d46a`, `31261b4`, and `a05805d` |

Note on `origin/wip/processors` (`fe26b1d`): `b154208` is not an ancestor of `3a1420a`. The 15 touched files are `cli/cli_tests.blood`, `cli/flags.blood`, `cli/lombok.blood`, `cli/lombok_tests.blood`, `cli/main.blood`, `cli/processors.blood` (266 lines), `cli/processors_tests.blood` (20 lines), `cli/router.blood`, `cli/sneaky.blood`, `cli/typed.blood`, `cli/worker_loop.blood`, `gen/gen.blood`, plus 3 mode-only (`0` line) changes under `tools/` (`tools/oracle.py`, `tools/oss_compile_test.py`, `tools/test_bazel_worker.py`).

### 1.2 Exact Commit Chain for `fix/3b2-*`

- **`06a1110` (`fix/3b-lombok-processors`) — 13 files, +3100 / -47 vs `3a1420a`:**
  - Ports `origin/wip/lombok` (`3aed31a`) and `origin/wip/processors` (`fe26b1d`) while keeping `work/merge`'s `TypedKeep` incremental path, `-implicit:none`/`-implicit:class`, Linux JVM detection, and 3A.1–3A.4 `gen/` fixes.
  - Drops the 3 spurious mode-only changes in `tools/*.py`.
  - Improves `cli/processors.blood` over `fe26b1d` (267 vs 266 lines) with two safety fixes: `part_no == 1` guard before reading the `Code` attribute in `peek()`, and `hex32(std.hash.blake3(raw.view_of()))` in `claims_of()`.
- **`06a1110..426a130` (`fix/3b2-ap-gating-audit`) — 2 files, +265:**
  - `ap/ap_gating_tests.blood` (153 lines) — `processor_cp_key` invalidation, `ApRequest` binary round-trips, fallback flag preservation, and embedded helper flag-forwarding invariants.
  - `docs/ap-gating-audit.md` (112 lines) — corpus scan of 4,729 JARs and findings F1–F8.
- **`426a130..92fbe07` (`fix/3b2-ap-gating-fixes`) — 4 files, +264 / -12:**
  - `cli/processors.blood` (+122 / -..., now 367 lines) — implements F1, F2, F4, F7.
  - `cli/processors_tests.blood` (+144, now 164 lines) — 5 new unit tests covering F1/F2/F4/F7.
  - `ap/helper_java.blood` (+6 / -...) — implements F8 (`--processor-module-path` / `--processor-module-path=` and removes `|| "-s".equals(a)` from `mkdirs()`).
  - `ap/ap_gating_tests.blood` (+4) — asserts `--processor-module-path` handling and absence of `-s` `mkdirs()`.
- **`92fbe07..ba5d46a` (`fix/3b2-ap-gating-tests`) — 1 file, +511:**
  - `cli/ap_gating_edge_tests.blood` (511 lines) — 12 pure unit tests exercising edge cases for F1 (`repeatable_matches`, `class_names`, `has_bytes`, `peek` `@Repeatable` decoding), F2 (`is_jdk_claim`), F4 (`is_public_concrete`, `has_public_ctor`), F7 (`getSupportedSourceVersion` descriptor, empty/blank claims, `services`), and F8 (`--processor-module-path` and skipping `-s` `mkdirs()`).

### 1.3 Related `ap/` Commits on `work/merge`

- **`8b28385` (`fix/3e-ap-bugs-fix`) — 3 files, +326 / -36 vs `c483b53`:**
  - `ap/helper_java.blood` — adds `updateChecksum` / `headerAndPayloadChecksum`, verifies frame version/length/checksum in both server and loop modes, replies on `OP_SHUTDOWN`, validates `argc`, uses try-with-resources for `RandomAccessFile`, marks `getOrCreateLoader` `synchronized`, and classifies `--add-opens`, `--patch-module`, `--upgrade-module-path` in `takesValueOpt`.
  - `ap/live.blood` — rewrites `parse_jvm_dir_version` to skip arch segments (`x86_64`, etc.) and adds the opcode/sequence-checked response decoder in `ap/live.blood`.
  - `ap/ap_bugs_fix_tests.blood` (177 lines).
- **`8b28385..31261b4` (`fix/3f-ap-helper-opts-fix`) — 2 files, +231 / -17:**
  - `ap/helper_java.blood` (+84 / -17) — adds `resolveSystemValue`, `resolveModuleSpecPath`, `PATH_LIST_EQ_PREFIXES`, `resolveEqualsOpt` (covering `--class-path=`, `--processor-path=`, `--module-path=`, `--source-path=`, `--boot-class-path=`, `--upgrade-module-path=`, `--processor-module-path=`, `--module-source-path=`, `--patch-module=`, `--system=`), expands `isSinglePathOpt` / `isPathListOpt` / `takesValueOpt` for JDK 8–25 options (including `-Xmaxerrs`, `-Xmaxwarns`). **Still retains** `if ("-d".equals(a) || "-s".equals(a)) { new File(resolved).mkdirs(); }` at line 228.
  - `ap/helper_opts_fix_tests.blood` (164 lines).
- **`a05805d` (`fix/3f-cli-diag-implicit-fixes`) — 5 files, +236 / -6 vs `c483b53`:**
  - `ap/live.blood` — adds pure `combine_helper_output(stdout, stderr)` and uses it in `run_helper_one_shot()` so stdout is not dropped when stderr is non-empty.
  - `cli/typed.blood` — adds pure `is_valid_diag_limit(s)` and enforces it for `-Xmaxerrs` / `-Xmaxwarns` in `harmless()`.
  - `ap/java_home_linux_tests.blood` (59 lines), `cli/implicit_flag_tests.blood` (96 lines), `docs/cli-diag-audit.md` (47 lines).

---

## 2. What Is Already Implemented

On `fix/3b2-ap-gating-tests` (`ba5d46a`), **Half A (processor gating)** is implemented end-to-end:

- **CLI & routing wiring**
  - `CompileOpts.proc_full` (`cli/flags.blood`) tracks explicit `-proc:full` (distinct from default `.Full` on JDK 23+).
  - `native_first(opts, tier)` (`cli/router.blood`) returns `opts.xplugins.len() == 0 && !(tier is .Normal)`, allowing `cli/main.blood` and `cli/worker_loop.blood` to enter the native typed path before falling back to the helper JVM.
  - `cli/main.blood` forwards explicit `-proc:full` to helper requests.
- **Discovery & classfile safety checks (`cli/processors.blood`, `cli/typed.blood`)**
  - `processors_run(opts, jdk_version)` honors `-proc:none` and JDK 23+ opt-in discovery rules (`opts.proc_full || opts.processors.len() > 0 || opts.processor_path.len() > 0 || opts.proc_mode is .Only`).
  - `plugins_in(...)` refuses any `com.sun.source.util.Plugin` service class (or superclass up to 16 hops) declaring `autoStart`.
  - `processing(path, named, source)` inspects `META-INF/services/javax.annotation.processing.Processor` entries, validates explicit `-processor` names are found, routes Lombok JARs through BLAKE3 digest gating, and calls `claims_of(...)` on non-Lombok processors.
  - `claims_of(...)` / `quiet_new(...)` / `quiet_code(...)` enforce: `extends javax.annotation.processing.AbstractProcessor`, public concrete class and public no-arg `<init>()V` (**F4**), `@SupportedAnnotationTypes` present, no `<clinit>` / `init` / `getSupportedOptions` / dynamic `getSupportedAnnotationTypes`, exact descriptor check on `getSupportedSourceVersion()Ljavax/lang/model/SourceVersion;` (**F7**), straight-line side-effect-free constructor bytecode, and `part_no == 1` guard for `Code` attributes.
  - `claimed_in(...)` / `repeatable_claimed_in(...)` / `carried(...)` check: unicode-escaped identifiers, empty/wildcard claims (**F7**), module-qualified claim prefixes, JDK namespaces including `sun.` and `com.sun.` (**F2**), package-wildcard membership & classpath annotations (`@Inherited` and simple-name mentions via `s.mentions`), and `@Repeatable(Container.class)` targeting exact or `pkg.*` claims (**F1**).
  - `ap/helper_java.blood` resolves `--processor-module-path` / `--processor-module-path=` and skips `mkdirs()` for `-s` (**F8**).
- **Existing corpus audit evidence (`docs/ap-gating-audit.md`)**
  - 4,729 JARs scanned (137 unreadable): 38 processor JARs (54 `(jar, processor)` pairs), 0 plugin JARs, 0 `META-INF/versions/` service entries.
  - At `06a1110`, `log4j-core-2.17.1.jar` (`PluginProcessor`) was the only non-Lombok JAR passing `processing()` end-to-end; AutoValue, Dagger, Vavr, Log4j 2.17.2+, Sisu, Immutables, JBoss Logging, JMH, and Spring Boot Config processors are conservatively refused.
- **Wire-protocol structs already present (`ap/shm.blood`)**
  - `OP_RUN_AP` (`1`), `GeneratedSource { path, content }`, and AP response encoding/decoding are already defined and unit-tested in `ap/ap_tests.blood`.

---

## 3. What Is Missing

### 3.1 Half B — AP-Only JVM Round + Native Compilation (Not Implemented)

No branch currently implements letting the JVM run *only* the annotation processors and then compiling both original and generated sources natively:

1. **Helper JVM AP-only handler (`ap/helper_java.blood`)**
   - Lines 319 and 366 of `work/merge:ap/helper_java.blood` (lines 395 and 446 of `31261b4`) dispatch `OP_RUN_AP` to the full-compile fallback handler, which runs a full JDK compilation instead of an AP-only round (`-proc:only`).
   - Needs a dedicated AP-only handler (or explicit request flag) that executes only the processor phase with `-proc:only` (and a controlled generated-source output directory when `-s` is not given), captures generated `.java` / resource outputs plus diagnostics and exit code, and avoids emitting class files in the JVM.
2. **Client invocation wrapper (`ap/live.blood`)**
   - `ap/live.blood` only sends `OP_PING` and the fallback opcode (never `OP_RUN_AP`).
   - Needs a helper client function that sends an AP-only request, validates opcode/seq via the opcode/sequence-checked response decoder in `ap/live.blood` (from `8b28385`), preserves combined stdout+stderr via `combine_helper_output` (from `a05805d`), and returns generated source paths/contents + diagnostics + exit code.
3. **Two-phase driver (`cli/typed.blood`, `cli/main.blood`, `cli/worker_loop.blood`)**
   - When `processing(...)` finds a non-Lombok processor that cannot be skipped (either `claims_of()` fails on a dynamic/stateful processor like Dagger/AutoValue/Vavr, or `claimed_in()` hits a real annotation mention):
     - Currently `cli/typed.blood` returns `.Refused(...)` and delegates the entire compilation to the JDK compiler.
     - Missing: check preconditions for safe two-phase execution (no compiler plugins, no unsupported flags/diagnostics, AP-only exit code == 0, `-s` handling matches target expectations), invoke the AP-only JVM round, materialize or load generated sources (plus honor `-s` / `--generated_sources_output`), re-run `JavaSession` indexing/checking and native codegen over `original + generated` sources, and fall back to full JDK compilation if the AP round errors, generates unsupported features, or writes non-source class/resource outputs that native compilation does not emit.
4. **Incremental worker & cache contract (`cli/worker_loop.blood`, `worker/`)**
   - Needs a cache-key / invalidation rule linking processor JARs, `-A` options, `-processorpath` / `--processor-module-path`, and generated outputs so warm worker builds never serve stale generated sources or skip re-running processors when inputs change.
5. **Diagnostics & exit-code parity**
   - Processor-emitted `Messager` notes/warnings/errors from the AP-only round must be preserved identically alongside any native diagnostics (coordinate with `fix/3f4-diag-notes` and `fix/3c4-lint-paths`).

### 3.2 Remaining Half A Audit Gaps (`docs/ap-gating-audit.md`)

`92fbe07` resolved F1, F2, F4, F7, and F8. Three low-severity audit findings remain open:

- **F3 (Low — False-skip):** Multi-release JAR entries (`META-INF/versions/<N>/...`) are not inspected in `cli/processors.blood` or `cli/typed.blood` (`zip_list`/`zip_read` check only root paths). 0 of 4,729 cached JARs currently have versioned processor/plugin service files; recommended guard is to refuse or scan `META-INF/versions/` when `Multi-Release: true` is present in `META-INF/MANIFEST.MF`.
- **F5 (Low — False-skip):** `quiet_new()` does not inspect superinterfaces declaring default methods, whose `<clinit>` runs on class initialization (JVMS §5.5).
- **F6 (Low — Parity):** `cli/typed.blood:912` checks `(found.lombok || found.claims.len() > 0)` instead of tracking `found_any: bool`, so a discovered processor with `@SupportedAnnotationTypes({})` (0 claims) skips the JDK 21/22 implicit-processor note/refusal.

---

## 4. Conflicts & Risks Against `work/merge`, `31261b4`, and `a05805d`

### 4.1 Verified `git merge-tree --write-tree` Matrix

| Left | Right | Result | Conflicting File(s) |
|---|---|---|---|
| `work/merge` (`c483b53`) | `origin/wip/processors` (`fe26b1d`) | **CONFLICT** | `cli/cli_tests.blood`, `cli/flags.blood`, `cli/main.blood`, `cli/typed.blood`, `gen/gen.blood` |
| `work/merge` (`c483b53`) | `fix/3b2-ap-gating-fixes` (`92fbe07`) | CLEAN | — |
| `work/merge` (`c483b53`) | `fix/3b2-ap-gating-tests` (`ba5d46a`) | CLEAN | — |
| `work/merge` (`c483b53`) | `fix/3f-ap-helper-opts-fix` (`31261b4`) | CLEAN | — |
| `work/merge` (`c483b53`) | `fix/3f-cli-diag-implicit-fixes` (`a05805d`) | CLEAN | — |
| `fix/3b2-ap-gating-tests` (`ba5d46a`) | `fix/3b1-lombok-fixes` (`8e9de3c`) | CLEAN | — |
| `fix/3b2-ap-gating-tests` (`ba5d46a`) | `fix/3f-cli-diag-implicit-fixes` (`a05805d`) | CLEAN | — |
| `fix/3f-ap-helper-opts-fix` (`31261b4`) | `fix/3f-cli-diag-implicit-fixes` (`a05805d`) | CLEAN | — |
| `fix/3b2-ap-gating-tests` (`ba5d46a`) | `fix/3f-ap-helper-opts-fix` (`31261b4`) | **CONFLICT** | `ap/helper_java.blood` (2 hunks) |
| `fix/3c3d-flags-fixes` (`cf18a5a`) | `fix/3f-ap-helper-opts-fix` (`31261b4`) | **CONFLICT** | `ap/helper_java.blood`, `ap/live.blood` |
| `fix/3c-paths-edge-tests` (`fbb775c`) | `fix/3f-ap-helper-opts-fix` (`31261b4`) | **CONFLICT** | `ap/helper_java.blood`, `ap/live.blood` |
| `fix/3c3d-flags-fixes` (`cf18a5a`) | `fix/3e-ap-bugs-fix` (`8b28385`) | **CONFLICT** | `ap/helper_java.blood`, `ap/live.blood` |
| `fix/3b2-ap-gating-tests` (`ba5d46a`) | `fix/3c3d-flags-fixes` (`cf18a5a`) | **CONFLICT** | `ap/helper_java.blood`, `cli/cli_tests.blood`, `cli/flags.blood`, `cli/main.blood`, `cli/typed.blood` |
| `fix/3c4-lint-paths` (`e04e9e6`) | `fix/3f-cli-diag-implicit-fixes` (`a05805d`) | **CONFLICT** | `cli/typed.blood` (1 hunk in `harmless()`) |

### 4.2 Detailed Conflict & Semantic Risk Notes

1. **`ap/helper_java.blood` — three-way convergence (`3b2` × `3c3d` × `31261b4`)**
   - `fix/3b2-ap-gating-fixes` (`92fbe07`) adds `--processor-module-path` / `--processor-module-path=` and **removes** `|| "-s".equals(a)` from `mkdirs()` (F8 fix: the JDK compiler reports an error when `-s` does not exist and processors run).
   - `fix/3c3d-flags-fixes` (`cf18a5a`) refactors option resolution into `VALUES` + `resolveValue(base, opt, val)` with unified `--opt=val` handling, adds `-Djava.ext.dirs=` / `-Djava.endorsed.dirs=`, and still calls `mkdirs()` for both `-d` and `-s`.
   - `fix/3f-ap-helper-opts-fix` (`31261b4`, via `8b28385`) adds frame checksum verification, `synchronized getOrCreateLoader`, `resolveSystemValue`, `resolveModuleSpecPath`, `PATH_LIST_EQ_PREFIXES`, `resolveEqualsOpt`, `--module-source-path`, `--patch-module`, `--system`, `-Xmaxerrs`, `-Xmaxwarns`, `-profile`, `--module`, `--module-version`, `--default-module-for-created-files`, and **also** still calls `mkdirs()` for both `-d` and `-s` (line 228).
   - **Risk:** Accepting `3c3d` or `31261b4`'s `mkdirs()` line silently regresses F8 and breaks `ap/ap_gating_tests.blood` and `cli/ap_gating_edge_tests.blood` assertions.
   - **Required reconciliation:** Keep `8b28385`'s protocol/checksum/sync hardening, unify `3c3d`'s `resolveValue` / `VALUES` / `-Djava.ext.dirs=` / `-Djava.endorsed.dirs=` with `31261b4`'s `resolveSystemValue` / `resolveModuleSpecPath` / full JDK 8–25 option coverage (including `--processor-module-path` and `--processor-module-path=`), and **restrict `mkdirs()` to `"-d".equals(a)` only** (verify with `ap/ap_gating_tests.blood`, `cli/ap_gating_edge_tests.blood`, `ap/helper_opts_fix_tests.blood`, and `cli/paths_edge_tests.blood`).

2. **`ap/live.blood` — three-way convergence (`3c3d` × `8b28385` × `a05805d`)**
   - `fix/3c3d-flags-fixes` adds `jvm: Vec<str>` to `start_warm_helper_daemon` and `run_helper_one_shot`, plus `paths_as_given(...)`.
   - `fix/3e-ap-bugs-fix` (`8b28385`, parent of `31261b4`) rewrites `parse_jvm_dir_version` (skips arch segments) and adds the opcode/sequence-checked response decoder in `ap/live.blood`.
   - `fix/3f-cli-diag-implicit-fixes` (`a05805d`) adds `combine_helper_output` and updates `run_helper_one_shot` to combine stderr + stdout (textually disjoint from `8b28385` and `3c3d` except around the `run_helper_one_shot` signature).
   - **Required reconciliation:** Retain all three: `jvm: Vec<str>` + `paths_as_given` (`3c3d`), hardened `parse_jvm_dir_version` + the opcode/sequence-checked response decoder in `ap/live.blood` (`8b28385`), and `combine_helper_output` inside `run_helper_one_shot` (`a05805d`).

3. **`cli/typed.blood` — `harmless()` (`3c4-lint-paths` × `a05805d`)**
   - `fix/3c4-lint-paths` adds `is_module_inline_flag(a)` and `is_module_value_flag(a)` right above the `-Xmaxerrs` / `-Xmaxwarns` line.
   - `a05805d` splits `-Xmaxerrs` / `-Xmaxwarns` out to validate with `is_valid_diag_limit(v)`.
   - **Required reconciliation:** Keep `is_module_inline_flag` and `is_module_value_flag` **plus** the `is_valid_diag_limit` branch for `-Xmaxerrs` / `-Xmaxwarns`.

4. **Known Wave RD-3B convergences affecting `fix/3b2-*`**
   - `jdk_version < 22u16` guard at `cli/typed.blood:128` on `fix/3b2-ap-gating-fixes` must be scoped to Lombok/AP paths so `compared(release)` (`8u16..=25u16` from `fix/3c1c-jdk-notes`) stays active for non-AP compiles.
   - `LOMBOKS` allowlist: `fix/3b2-ap-gating-*` inherits `06a1110`'s 1-entry list (`1.18.38`); keep `fix/3b1-lombok-fixes`'s 5-entry list (`1.18.34`, `1.18.36`, `1.18.38`, `1.18.42`, `1.18.48`).
   - `TypedOutcome.Classes`: unify to 3-tuple `(classes, headers, said)` alongside `Failed`, `Fatal`, and `Rejected` (per `docs/merge-plan.md` §2.4).
   - `Gen.lines`: adopt `Lines` struct (needed for synthetic member line omission in `06a1110`) alongside `3e-perf-rd` cache fields and `3f5`'s `nest_depth`.

5. **Verification-status risk**
   - `a05805d` explicitly records that its commit is pure-authored (uncompiled/unrun); `ba5d46a` and `31261b4` also must be compiled and run through the test suite after Wave 2/3 reconciliation before declaring Half A landed.

---

## 5. Minimal Ordered Steps to Land §3B.2 Cleanly After Wave 2/3 Merges

Execute strictly after Wave 2 (`RD-2A`, `RD-2A-DOCS`, `RD-2B`) and Wave 3A (`RD-3A`) are green on `work/merge`:

1. **Refresh merge plan leaf tips (RD-3B input)**
   - Replace `fix/3b2-ap-gating-fixes` (`92fbe07`) with `fix/3b2-ap-gating-tests` (`ba5d46a`) in Wave RD-3B (it strictly includes `92fbe07` plus 12 pure edge-case tests in `cli/ap_gating_edge_tests.blood`).
   - Schedule `fix/3f-ap-helper-opts-fix` (`31261b4`, which strictly includes `fix/3e-ap-bugs-fix` `8b28385`) and `fix/3f-cli-diag-implicit-fixes` (`a05805d`) immediately after `RD-3B` (or folded into the same `ap/` + `cli/typed.blood` convergence commit so `ap/helper_java.blood` and `ap/live.blood` are reconciled once).
   - Drop `origin/wip/processors` (`fe26b1d`), `fix/3b-lombok-processors` (`06a1110`), and `fix/3b2-ap-gating-audit` (`426a130`) as superseded.
2. **Land Half A (AP gating) in Wave RD-3B**
   - Merge `fix/3b1-lombok-fixes` (`8e9de3c`), reconciling `Gen.lines`, `g.slots`, `ctor_call_at` + `kept`, scoped `jdk_version < 22u16`, and 5-entry `LOMBOKS`.
   - Merge `fix/3b2-ap-gating-tests` (`ba5d46a`) — clean sibling after `8e9de3c`.
   - Merge `fix/3c3d-flags-fixes` (`cf18a5a`) and sibling `fix/3c-paths-edge-tests` (`fbb775c`), reconciling `ap/helper_java.blood` so F8 (`-d`-only `mkdirs()`, `--processor-module-path` / `--processor-module-path=`) is preserved.
   - Merge `fix/3c4-lint-paths` (`e04e9e6`), unifying `TypedOutcome.Classes(classes, headers, said)` and `TypedFile`.
3. **Reconcile `31261b4` (`fix/3f-ap-helper-opts-fix`) and `a05805d` (`fix/3f-cli-diag-implicit-fixes`)**
   - Merge `31261b4` onto the converged RD-3B tip: keep `8b28385`'s protocol/checksum/sync hardening, unify `3c3d`'s `resolveValue` dispatcher with `31261b4`'s JDK 8–25 option helpers, and keep **`"-d".equals(a)` only** for `mkdirs()` (do not re-introduce `-s`).
   - Merge `a05805d`: keep `combine_helper_output()` in `run_helper_one_shot()` (retaining `3c3d`'s `jvm: Vec<str>` param), and merge `is_valid_diag_limit` into `harmless()` alongside `3c4`'s module-flag helpers.
   - Run full unit tests (`cli/processors_tests.blood`, `cli/ap_gating_edge_tests.blood`, `ap/ap_gating_tests.blood`, `ap/ap_bugs_fix_tests.blood`, `ap/helper_opts_fix_tests.blood`, `ap/java_home_linux_tests.blood`, `cli/implicit_flag_tests.blood`, `cli/paths_edge_tests.blood`) and confirm parity/corpus baselines show 0 regressions.
4. **Close remaining Half A audit items (small standalone PR)**
   - Add F3 (refuse or scan `META-INF/versions/` when `Multi-Release: true` is in `META-INF/MANIFEST.MF`).
   - Add F5 (reject superinterfaces with default methods / `<clinit>` in `quiet_new()`).
   - Add F6 (track `found_any: bool` on `Processing` so JDK 21/22 implicit discovery triggers even when `claims.len() == 0`).
   - Add targeted pure unit tests for F3/F5/F6 in `cli/ap_gating_edge_tests.blood`.
5. **Implement Half B (AP-only JVM round + native compile) in 3 small PRs**
   - **PR B1 — Helper protocol & server handler (`ap/helper_java.blood`, `ap/live.blood`, `ap/shm.blood`):** stop aliasing `OP_RUN_AP` to the full-compile fallback handler; run processors with `-proc:only`, return generated sources/resources, combined diagnostics, and exit code, validated with the opcode/sequence-checked response decoder in `ap/live.blood` and `combine_helper_output`.
   - **PR B2 — Two-phase driver (`cli/typed.blood`, `cli/main.blood`, `cli/worker_loop.blood`):** when gating cannot skip processors (and flags permit), execute the AP-only round, honor `-s` / `--generated_sources_output`, re-index original + generated sources, compile natively, and fall back to full JDK compilation on AP failure, generated resources/classes, or unsupported flags. Add worker cache-key invalidation for processor JARs, `-A` flags, and generated outputs.
   - **PR B3 — Real-processor parity validation (`REMAINING.md` §3F.3):** validate byte-for-byte class equality and diagnostic parity on real AP repositories (starting with `log4j-core-2.17.1`, AutoValue, Dagger, Vavr, and Immutables) before widening default enablement.
