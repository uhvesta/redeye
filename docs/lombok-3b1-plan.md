# Native Lombok Landing Plan (3B.1)

Plan to land native Lombok support (section 3B.1 of `REMAINING.md`) on `work/merge` in `uhvesta/redeye` and `work/wave2` in `uhvesta/langserve`, and to close the Lombok-driven Normal-fallback repositories in the 185-repo corpus (12 of 13 Normal-fallback repos on the prior macOS baseline; 14 repos flagged for Lombok on the Linux x86-64 baseline of 18 Normal-fallback repos).

> Scope note: This document is based purely on read-only repository inspection (`git log`, `git diff --stat`, `git show`, `git merge-tree`) and black-box findings already recorded in `fix/3b1-lombok-doc-fix:docs/lombok-coverage.md`. No builds, tests, or pushes were run while authoring this plan.

---

## 1. Branch and Commit Inventory

### 1.1 `uhvesta/redeye`

Base branch: `work/merge` at `c483b53` (`tools: port gcj harness to tools/corpus/gcj and add val_round2.tsv (10 repos)`).
`work/merge:package.lock` currently pins `langserve` and `java_frontend` at `16c67e0e9dffef6d834428b914d30ebc753a380b`.

| Branch | Tip Commit | Merge-base with `work/merge` | Commits Ahead | Files Touched (vs merge-base) | Notes |
| --- | --- | --- | ---: | --- | --- |
| `origin/wip/lombok` | `3aed31a` (2026-12-30) | `b154208` | 1 | 13 files (`+2657 / -60`): `cli/cli_tests.blood`, `cli/flags.blood`, `cli/lombok.blood` (+1551), `cli/lombok_tests.blood` (+151), `cli/main.blood`, `cli/router.blood`, `cli/sneaky.blood` (+639), `cli/typed.blood`, `cli/worker_loop.blood`, `gen/gen.blood`, plus mode-only diffs on `tools/oracle.py`, `tools/oss_compile_test.py`, `tools/test_bazel_worker.py` | Raw WIP snapshot ("unfinished and not tested as a whole"). Does not update `package.lock`. |
| `origin/wip/processors` | `fe26b1d` (2026-12-30) | `b154208` | 1 | 15 files (`+2961 / -60`): everything in `origin/wip/lombok` plus `cli/processors.blood` (+266), `cli/processors_tests.blood` (+20), and `cli/typed.blood` (+88/-35 vs `3aed31a`) | Strictly a superset of `origin/wip/lombok`. Covers section 3B.2 (annotation processor gating). |
| `fix/3b-lombok-processors` | `06a1110` (2026-12-31) | `3a1420a` (1 commit behind `work/merge`) | 1 | 13 files (`+3100 / -47`): ports `origin/wip/lombok` + `origin/wip/processors` onto `3a1420a`; drops mode-only `tools/*.py` diffs; updates `gen/switch_join_tests.blood` for `Lines` struct | Adds safety guards (see Section 2.1). Preserves `TypedKeep`, `-implicit:none/-implicit:class`, Linux JDK detection, and 3A.1–3A.4 `gen/` fixes. Does not update `package.lock`. |
| `fix/3b1-lombok-corpus-audit` | `6bbfb33` (2027-01-01) | `3a1420a` | 2 (`06a1110`, `6bbfb33`) | 14 files (`+3268 / -47`): adds `docs/lombok-coverage.md` (+142) and expands `cli/lombok_tests.blood` (+26) | Corpus audit covering 205 repos (185 + `val_round1` + `val_round2`) and refusal guard tests. |
| `fix/3b1-lombok-fixes` | `8e9de3c` (2027-01-01) | `3a1420a` | 3 (`06a1110`..`8e9de3c`) | 14 files (`+3338 / -47`): updates `cli/lombok.blood` (+13/-8), `cli/lombok_tests.blood` (+75), `cli/typed.blood` (+4/-2), `docs/lombok-coverage.md` (+158) | Gates wildcard `@Jacksonized`, adds `@Wither` alias, walks back dotted qualifiers for `lombok.val`/`lombok.var`, expands `LOMBOKS` allowlist from 1 to 5 digests. |
| `fix/3b1-lombok-doc-fix` | `394a5fa` (2027-01-01) | `3a1420a` | 4 (`06a1110`..`8e9de3c`, `394a5fa`) | 14 files (`+3338 / -47`): updates `docs/lombok-coverage.md` (+20/-20) | Reconciles `docs/lombok-coverage.md` with `8e9de3c`. Sibling branch to `fix/3b1-lombok-edge-tests` (does **not** contain `cli/lombok_edge_tests.blood`). |
| `fix/3b1-lombok-edge-tests` | `4f56c7f` (2027-01-01) | `3a1420a` | 4 (`06a1110`..`8e9de3c`, `4f56c7f`) | 15 files (`+3838 / -47`): adds `cli/lombok_edge_tests.blood` (+500) | Adds edge-case unit tests for `8e9de3c` fixes and pure helpers. Sibling branch to `fix/3b1-lombok-doc-fix` (does **not** contain `394a5fa`). |
| `fix/3b1-lombok-docs` | `7382527` (2027-01-01) | `c483b53` (`work/merge`) | 1 | 1 file (`+124`): `docs/architecture.md` | General architecture overview (4-tier router, `langserve` delegation, clean-room rule, parity/oracle/corpus harnesses). Not Lombok-specific code. |

Note: `redeye` has no `work/wave2` branch; only `langserve` does.

### 1.2 `uhvesta/langserve`

`work/java-merge` is at `6bcdb06d` (7 commits ahead of `16c67e0e`, which `redeye` `work/merge:package.lock` pins).
`work/wave2` is at `231f1ff2` (136 commits ahead of `work/java-merge`).

| Branch | Tip Commit | Merge-base with `work/java-merge` | Commits Ahead | Files Touched (vs merge-base) | Notes |
| --- | --- | --- | ---: | --- | --- |
| `origin/work/java-lombok` | `76f1de4e` (2026-12-30) | `d4b85fa7` | 4 | 5 files (`+138 / -13`): `engine/idx/jar.blood` (+79), `engine/sem/java.blood` (+1/-1), `engine/sem/java_relate_tests.blood` (+14), `engine/sem/ty.blood` (+2), `java_frontend/jdk.blood` (+54/-10) | `b40c2e0a` (`World.no_lombok`), `d485cb9e` (`zip_holds`), `ba8c7802` (stepped `JavaSession`), `76f1de4e` (`zip_read`, `zip_list`). |
| `fix/3b1-lombok-ls` | `a51fab24` (2026-12-31) | `16c67e0e` | 1 | Same 5 files (`+138 / -13`) | Squashed port of all 4 `origin/work/java-lombok` commits onto `16c67e0e`, plus local file header signature check (`0x04034b50`) in `zip_read`. |
| `fix/3b1-lombok-ls-edge-tests` | `5c93dcba` (2027-01-01) | `16c67e0e` | 2 (`a51fab24`, `5c93dcba`) | 6 files (`+698 / -13`): adds `java_frontend/lombok_zip_edge_tests.blood` (+560) | Edge-case tests for `no_lombok`, stepped `JavaSession`, and `zip_*` helpers. |

Note: `fix/3b1-lombok-ls` (`a51fab24`) is based on `16c67e0e`, **not** `work/java-merge` (`6bcdb06d`) or `work/wave2` (`231f1ff2`). Comparing `origin/work/java-lombok` to `a51fab24` shows only the 1-line zip signature check in `engine/idx/jar.blood` beyond the 23 files (`+2528 / -148`) added between `d4b85fa7` and `16c67e0e`.

---

## 2. What Is Already Implemented vs Missing

### 2.1 Already Implemented (across `fix/3b1-lombok-ls*` + `fix/3b1-lombok-*`)

**`langserve` side (`a51fab24` + `5c93dcba`):**
- `World.no_lombok: bool = false` in `engine/sem/ty.blood`, gating `Q.java_file_has_lombok` in `engine/sem/java.blood` so Lombok annotations synthesize no members when disabled.
- Regression test in `engine/sem/java_relate_tests.blood`.
- Stepped `JavaSession` API in `java_frontend/jdk.blood`: `open_with(..., lombok: bool = true)`, `indexed(...)`, `mentions(i, word)`, `replace(i, source)`, and `check(j)`.
- Zip/directory helpers in `engine/idx/jar.blood`: `zip_holds`, `zip_read` (with `0x04034b50` local file header validation, size caps, store/deflate support), and `zip_list`.
- 560 lines of edge-case tests in `java_frontend/lombok_zip_edge_tests.blood`.

**`redeye` side (`06a1110` → `6bbfb33` → `8e9de3c`, plus `4f56c7f` and `394a5fa`):**
- Native source rewriting (`cli/lombok.blood`, 1,559 lines) and `@SneakyThrows` bytecode rewriting (`cli/sneaky.blood`, 639 lines), plus safety guards added during porting (`06a1110`):
  - Early return on malformed AST in `unlombok`.
  - `x.n < 2u32` guard and pre-bound field values in `Un.fields`.
  - Constant pool tags `19`/`20` in `Anew.read_pool` and bounds check `at + 3 >= 8 + ln` after `sneakyThrow` in `Anew.code`.
  - `part_no == 1` guard for `Code` attribute in `cli/processors.blood:peek`.
  - `hex32` wrapper for `std.hash.blake3` (`[u8; 32]`).
- Supported annotations: `@Getter` (incl. `lazy = true`), `@Setter`, `@Data`, `@Value`, `@With`, `@Wither` (`8e9de3c`, alias of `@With` with field-level quirk blur), `@NoArgsConstructor` (incl. `force = true`), `@RequiredArgsConstructor`, `@AllArgsConstructor`, `@ToString` (`.Exclude`, `.Include`), `@EqualsAndHashCode` (`.Exclude`, `.Include`), `@Builder` (class/static method/ctor), `@Builder.Default`, `@Singular`, `@UtilityClass`, `@FieldDefaults`, `@NonFinal`, `@PackagePrivate`, `@Accessors` (`fluent`, `chain`), `@NonNull`, `@Synchronized`, `@Cleanup`, `@SneakyThrows`, `@Slf4j`, `@Log4j2`, `@Log4j`, `@CommonsLog`, `@JBossLog`, `@Log`, `@Generated`.
- `lombok.config` allowlist (`plain_config`): `config.stopBubbling=true`, `lombok.addLombokGeneratedAnnotation=true`, blanks, and `#` comments.
- JAR BLAKE3 allowlist (`cli/typed.blood:LOMBOKS`): 5 digests (`1.18.34`, `1.18.36`, `1.18.38`, `1.18.42`, `1.18.48`).
- `gen/gen.blood`: `Written`/`Lines` tracking, optional `written` parameter on `Gen.file`, and synthetic closing-brace line omission (with `gen/switch_join_tests.blood` updated).
- CLI/worker integration: `CompileOpts.proc_full` (`cli/flags.blood`), `native_first` (`cli/router.blood`), `-proc:full` forwarding (`cli/main.blood`), worker gate (`cli/worker_loop.blood`), `TypedKeep` with `ws.w.no_lombok = true` and `without_utility_class` (`cli/typed.blood`), and stepped `JavaSession.indexed`/`mentions`/`replace`/`check` for Lombok builds.
- Section 3B.2 processor gating (`cli/processors.blood`, 267 lines, `cli/processors_tests.blood`, 20 lines): inspects `META-INF/services/javax.annotation.processing.Processor` and `@SupportedAnnotationTypes` via `langserve.zip_read`/`zip_list`.

### 2.2 What Is Still Missing or Incomplete

**Integration / repo-level gaps:**
1. **`package.lock` pin bump:** None of the `redeye` Lombok branches update `package.lock`. `work/merge` still pins `langserve` `16c67e0e`, which lacks `World.no_lombok`, stepped `JavaSession`, and `zip_holds`/`zip_read`/`zip_list`. `cli/typed.blood` and `cli/processors.blood` will not compile until `package.lock` points to a `langserve` commit containing `a51fab24`.
2. **Sibling branch split in `redeye`:** `fix/3b1-lombok-edge-tests` (`4f56c7f`) and `fix/3b1-lombok-doc-fix` (`394a5fa`) both branch from `8e9de3c`. Neither contains the other's commit.
3. **End-to-end verification:** The ported `redeye` and `langserve` branches have not yet been merged into `work/merge` / `work/wave2` or measured against the 185-repo corpus, `val_round1`, `val_round2`, or `tools/parity.py`.
4. **Corpus baseline discrepancy:** `REMAINING.md` §2 records 12 of 13 Normal-fallback repos as Lombok on the prior macOS baseline (with `mockito` as the 13th). On the Linux x86-64 baseline (`tools/corpus/results.tsv`, 18 Normal-fallback repos), `docs/lombok-coverage.md` classifies the 14 repos flagged with Lombok as:
   - 11 consumer repos (`paascloud-master`, `eladmin`, `testcontainers-java`, `COLA`, `SpringBlade`, `so-novel`, `JustAuth`, `feign`, `zuul`, `SpringBoot-Labs`, `SpringAll`).
   - 2 non-usage repos with string/comment/reflection references only (`Mapper`, `error-prone`).
   - 1 self-hosted repo (`lombok`, 532 fixture files).
   - Plus 4 additional consumer repos outside that 14-repo list (`webmagic`, `mapstruct`, `jdbi`, `snakeyaml`) and 1 in `val_round2` (`cyclops`).

**Feature gaps ranked by consumer corpus impact (from `docs/lombok-coverage.md`):**
1. **Unlisted Lombok JAR versions (>=7 repos):**
   - `1.18.30` (`JustAuth`, `testcontainers-java`): intentionally excluded (defaults `lombok.addLombokGeneratedAnnotation = false` and emits `lombok.Lombok.sneakyThrow`).
   - `1.18.32` (`webmagic`): intentionally excluded (defaults `lombok.addLombokGeneratedAnnotation = false`).
   - Older unverified pins: `1.18.22` (`COLA`), `1.18.12` (`SpringBoot-Labs`), `1.18.4` (`cyclops`), `1.16.14` (`paascloud-master`).
   - Note: `1.18.38` itself was noted as not locally cached during the `8e9de3c` audit (sits between verified `1.18.36` and `1.18.42`).
2. **`lombok.val`** (2 repos, 27 files, 101 occurrences: `cyclops`, `feign`) — currently refused (including qualified forms without imports).
3. **`lombok.experimental.Delegate`** (1 repo, 9 files: `testcontainers-java`, incl. `types=` and `excludes=`) — currently blurred.
4. **`onMethod_` on `@Getter`/`@Setter`** (1 repo, 2 files: `eladmin`) — currently refused.
5. **`lombok.config` `lombok.copyableAnnotations`** (1 repo: `jdbi`) — currently refused by `plain_config`.
6. **Warning-gated fallbacks (`Un.warn`, native only with `-nowarn`):**
   - `@Data` on subclass without `@EqualsAndHashCode` (4 repos, 45 files: `COLA`, `JustAuth`, `testcontainers-java`, `eladmin`).
   - `@EqualsAndHashCode` on subclass without explicit `callSuper` (1 repo, 5 files: `cyclops`).
7. **Zero-consumer-repo features** (only in `lombok`'s own fixtures; defer): `@SuperBuilder`, `@ExtensionMethod`, `@Jacksonized` expansion, `@FieldNameConstants`, `@Locked`, `@WithBy`, `@StandardException`, `@Builder(setterPrefix=...)`, `@Builder.ObtainVia`, `@Accessors(prefix=..., makeFinal=...)`, `@CustomLog`, `@Flogger`, `@XSlf4j`, `@Helper`, `@Tolerate`, `lombok.var`, remaining `lombok.config` keys.
8. **Section 3B.2 `TRIED` allowlist:** `cli/processors.blood:TRIED` is currently empty (`[str; 0]`), so non-Lombok processors rely purely on `@SupportedAnnotationTypes` inspection and fall back whenever sources use matching annotations.

---

## 3. Risks and Conflicts Against `work/merge` and `work/wave2`

### 3.1 `uhvesta/langserve` Conflicts

| Target Branch | Candidate Branch | `git merge-tree` Result | Details |
| --- | --- | --- | --- |
| `work/java-merge` (`6bcdb06d`) | `origin/work/java-lombok` (`76f1de4e`) | **No text conflicts** | 4 files changed in both (`jar.blood`, `java.blood`, `java_relate_tests.blood`, `ty.blood`), all auto-merge cleanly. |
| `work/java-merge` (`6bcdb06d`) | `fix/3b1-lombok-ls-edge-tests` (`5c93dcba`) | **No text conflicts** | Same 4 files auto-merge cleanly; adds `java_frontend/lombok_zip_edge_tests.blood`. |
| `work/wave2` (`231f1ff2`) | `fix/3b1-lombok-ls-edge-tests` (`5c93dcba`) | **1 text conflict in `engine/idx/jar.blood`** | Adjacent insertion right after `Jar.open_uncached`: `work/wave2` inserts `jar_class_start`, while `fix/3b1-lombok-ls` inserts `zip_holds`, `zip_read`, `zip_list`. Trivial resolution: keep both. |

**Semantic risk on `langserve` `work/wave2`:**
- `work/wave2` heavily modified `engine/sem/java.blood` (421 lines changed vs `work/java-merge`, including around `java_file_has_lombok` call sites) and `engine/sem/ty.blood` (`Ty.known`, `Ty.is_java`, `Ty.show`, `Q.no_unchecked`). Even though `git merge-tree` reports no text conflict in those files, `no_lombok` gating must be re-tested after merging onto `work/wave2`.
- `java_frontend/jdk.blood` was not touched by `work/wave2`, so the stepped `JavaSession` API merges cleanly.

### 3.2 `uhvesta/redeye` Conflicts

| Target Branch | Candidate Branch | `git merge-tree` Result | Details |
| --- | --- | --- | --- |
| `work/merge` (`c483b53`) | `origin/wip/lombok` (`3aed31a`) or `origin/wip/processors` (`fe26b1d`) | **Heavy conflicts (5 files, 13 hunks)** | `cli/cli_tests.blood` (1), `cli/flags.blood` (2), `cli/main.blood` (1), `cli/typed.blood` (8), `gen/gen.blood` (1), plus mode-only diffs on `tools/oracle.py`, `tools/oss_compile_test.py`, `tools/test_bazel_worker.py`. **Do not merge raw `origin/wip/*`.** |
| `work/merge` (`c483b53`) | `fix/3b1-lombok-edge-tests` (`4f56c7f`) | **No conflicts** | `work/merge` only added `tools/corpus/gcj/*` and `tools/corpus/val_round2.tsv` after `3a1420a`. |
| `work/merge` (`c483b53`) | `fix/3b1-lombok-doc-fix` (`394a5fa`) | **No conflicts** | Clean cherry-pick on top of `fix/3b1-lombok-edge-tests`. |

**Operational / behavioral risks in `redeye`:**
- **Dependency coupling (§3B.2):** `cli/typed.blood` imports and calls `langserve.zip_read` / `langserve.zip_holds`, and `cli/processors.blood` calls `langserve.zip_read` / `langserve.zip_list`. Even if Lombok (§3B.1) were split from processor gating (§3B.2), the `langserve` zip helpers are still required. Keeping `06a1110` as a combined §3B.1 + §3B.2 port avoids re-splitting `cli/typed.blood`.
- **Fallback behavior on unverified jars:** Any Lombok JAR whose BLAKE3 digest is not in `LOMBOKS` (including `1.18.30`, `1.18.32`, `1.18.22`, `1.18.12`, `1.18.4`, `1.16.14`) immediately falls back with `"another version of Lombok: $p"`. Without version/config-specific rules for `1.18.30`/`1.18.32`, those consumer repos will remain Normal fallbacks even after landing `8e9de3c`.
- **Byte-equality risk for `@Wither` and `LOMBOKS`:** `1.18.38` was not directly re-run in the local cache during the `8e9de3c` audit; confirm `1.18.38` parity once cached and verify JDK 24 reference output across all 5 allowlisted digests.
- **No silent wrong code:** Unknown/unsupported annotations refuse (`u.no`) or blur (`u.vague`) rather than guessing; keep this invariant for every new feature (`val`, `@Delegate`, `onMethod_`, `copyableAnnotations`).
- **Incremental `TypedKeep` interaction:** Verify that `ws.w.no_lombok = true` on `TypedKeep` does not change behavior for non-Lombok incremental builds in `incfuzz.py` or `work/merge` worker parity checks.
- **Divergent sibling branches:** Remember to pick up **both** `4f56c7f` (`cli/lombok_edge_tests.blood`) and `394a5fa` (`docs/lombok-coverage.md`), rather than only one.

---

## 4. Minimal Ordered Steps to Land Natively and Clear Fallback Repos

### Phase A — Land the Already-Ported Stack (3B.1 + 3B.2 Baseline)

1. **Merge `langserve` Lombok support into `work/wave2` (or `work/java-merge` first if `work/wave2` is not ready to pin):**
   - Cherry-pick/rebase `fix/3b1-lombok-ls` (`a51fab24`) and `fix/3b1-lombok-ls-edge-tests` (`5c93dcba`) — preferable to raw `origin/work/java-lombok` because `a51fab24` includes the `0x04034b50` zip header check and `5c93dcba` adds 560 lines of edge tests.
   - Resolve the single additive conflict in `engine/idx/jar.blood` by keeping both `jar_class_start` and `zip_holds`/`zip_read`/`zip_list`.
   - Run the `langserve` Java test suite (including `lombok_zip_edge_tests.blood` and `java_relate_tests.blood`) and confirm zero regressions.
   - Push/record the resulting `langserve` commit SHA.

2. **Land `redeye` ported stack onto `work/merge`:**
   - Start from `fix/3b1-lombok-edge-tests` (`4f56c7f`, which includes `06a1110`, `6bbfb33`, `8e9de3c`, and `cli/lombok_edge_tests.blood`), rebase/merge onto `work/merge` (`c483b53`).
   - Cherry-pick `394a5fa` from `fix/3b1-lombok-doc-fix` so `docs/lombok-coverage.md` matches `8e9de3c`.
   - Optionally cherry-pick `7382527` (`docs/architecture.md`) separately if wanted (independent of Lombok).
   - Bump `package.lock` in `redeye` to the `langserve` commit from Step 1 (updating both `langserve` and `java_frontend` entries and their BLAKE3 hashes).
   - **Skip** raw `origin/wip/lombok` (`3aed31a`) and `origin/wip/processors` (`fe26b1d`) — their code is already ported with safety guards in `06a1110`.

3. **Verify baseline gates (per `REMAINING.md` §4):**
   - Run `blood test` (confirm all unit tests pass, incl. `cli/lombok_tests.blood`, `cli/lombok_edge_tests.blood`, `cli/processors_tests.blood`, and second-run caching `executed=0`).
   - Run `tools/oracle.py` and `tools/parity.py` (CLI and worker, verifying no regressions in non-Lombok tiers).
   - Run `tools/corpus/corpus.py rd` across the 185-repo corpus (plus `val_round1` / `val_round2`) and record a new row in `tools/corpus/results.tsv`.
   - Confirm 0 differing classes and 0 extra classes on every natively compiled Lombok repo (`feign`, `snakeyaml`, `so-novel`, `zuul`, `mapstruct`, `SpringAll`, `SpringBlade`, `eladmin` minus `onMethod_`, `COLA` `1.18.34` pin minus subclass warnings, `testcontainers-java` `1.18.38` pin minus `@Delegate`/warnings, etc.).

### Phase B — Eliminate the Remaining Lombok Normal-Fallback Repos

Order by repo/file leverage, verifying byte-for-byte equality against the reference compiler at each step:

4. **Version/config-specific rules for `1.18.30` and `1.18.32` (and evaluate older pins):**
   - Unlocks `JustAuth` (`1.18.30`), `testcontainers-java` (`1.18.30` mix), and `webmagic` (`1.18.32`) without falsely allowlisting mismatched default behavior:
     - Support per-version defaults (`addLombokGeneratedAnnotation = false` for `1.18.30`/`1.18.32` unless overridden in `lombok.config`).
     - Support `1.18.30` `@SneakyThrows` emission (`lombok.Lombok.sneakyThrow`) or gate it cleanly.
   - Audit the remaining older pins (`COLA` `1.18.22`, `SpringBoot-Labs` `1.18.12`, `cyclops` `1.18.4`, `paascloud-master` `1.16.14`) via black-box class-file comparison before adding any digest or version rule.

5. **Implement `lombok.val` (2 repos, 27 files, 101 occurrences: `cyclops`, `feign`):**
   - Requires `langserve` type inference for local variable initializers (including non-denotable types and enhanced-for loops) and `final` local rewriting; do **not** blindly rewrite to Java 10+ `final var`.

6. **Implement `lombok.experimental.Delegate` (1 repo, 9 files: `testcontainers-java`):**
   - Handle basic delegation plus `types=` and `excludes=`, resolving delegated member signatures via `langserve` before bytecode generation.

7. **Small targeted unlocks:**
   - `onMethod_` on `@Getter`/`@Setter` (2 files in `eladmin`).
   - `lombok.config` `lombok.copyableAnnotations` (1 config in `jdbi`).
   - Warning-gated subclass `@Data` / `@EqualsAndHashCode` handling if exact warning parity is desired (4 repos, 45 files + 1 repo, 5 files), or keep warning-gated until §3C.4 (`-Xlint`/warnings) lands.

8. **Re-run corpus & update `REMAINING.md` / `tools/corpus/results.tsv`:**
   - Re-measure the 185-repo corpus (and `val_round1`/`val_round2`) to confirm Lombok Normal-fallback repos drop to 0 (leaving only non-Lombok refusals such as `mockito`, plus any unverified non-Lombok processors under §3B.2).
   - Defer 0-consumer-repo features (`@SuperBuilder`, `@ExtensionMethod`, `@FieldNameConstants`, `@Locked`, `@WithBy`, `@StandardException`, `@CustomLog`, `@Flogger`, `@XSlf4j`) until real corpus repos require them.

### Dependency Note: Section 3B.2 (`wip/processors`)

- `origin/wip/processors` (`fe26b1d`) is already integrated into `06a1110` alongside Lombok (`cli/processors.blood`, `cli/processors_tests.blood`, and `cli/typed.blood`).
- Both §3B.1 and §3B.2 depend on the same `langserve` zip helpers (`zip_read`, `zip_holds`, `zip_list`) from `fix/3b1-lombok-ls` (`a51fab24`).
- For §3B.2 beyond gating (running non-Lombok processors in a JVM and compiling natively afterward), `cli/processors.blood:TRIED` remains empty; populating/testing real processors belongs to follow-up §3B.2 / §3F.3 work and does **not** block landing §3B.1.
