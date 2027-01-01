# `REMAINING.md` Update Checklist (Wave 2 `a0924a4` & Wave 3 `557d4f1`)

Audit baseline: `REMAINING.md` at `a0924a4` (last modified in `5182e43`; untouched in both `5182e43..a0924a4` and `a0924a4..557d4f1`).
This checklist records only verified git/file state; do **not** fill in benchmark, test, or corpus numbers until the corresponding gate actually runs.

## 1. Verified Git & Manifest State

| Ref / Range | Fact |
|---|---|
| `main` | `2dd946d` (`merge-base main a0924a4` = `2dd946d`) |
| `5182e43` | last commit touching `REMAINING.md` |
| `5182e43..a0924a4` | 202 commits (`stage/wave2-ultra-plus`) |
| `a0924a4..557d4f1` | 109 commits (`stage/redeye-w3-ultra-6`; `a0924a4` is an ancestor of `557d4f1`) |
| `package.lock` | pins `langserve` and `java_frontend` to `6bcdb06daf1e3a1103b52c20d5759c4d2e71dfe8` (`6bcdb06d`) on both `a0924a4` and `557d4f1` |

## 2. Corpus TSV Audit (`tools/corpus/*.tsv` on `a0924a4` and `557d4f1`)

No `val_round*.tsv` or `results.tsv` diff exists between `a0924a4` and `557d4f1`.

| File | Rows | Releases | SHAs | Duplicates / Overlaps | `files compared` total | Notes |
|---|---:|---|---|---|---:|---|
| `tools/corpus/repos.tsv` | 185 | 185× `17` | all 40-hex | 0 / 0 | 29,184 | matches prior macOS arm64 count; Linux 3A ran 34,935 files |
| `tools/corpus/val_round1.tsv` | 10 | 9× `17`, 1× `21` | all 40-hex | 0 / 0 | 5,902 | all non-zero |
| `tools/corpus/val_round2.tsv` | 10 | 8× `17`, 2× `21` | all 40-hex | 0 / 0 | 4,129 | all non-zero |
| `tools/corpus/val_round3.tsv` | 10 | 7× `17`, 1× `24`, 2× `25` | all 40-hex | 0 / 0 | 0 | **all 10 rows are `0`** (added in `3ce453f`, not yet run) |
| `tools/corpus/results.tsv` | 2 | n/a | n/a | n/a | n/a | 1-indexed data rows — row 1 (file line 2): `fa1bb35ca` / `efa4e2071`; row 2 (file line 3): `e1bcc95+3a` / `6bcdb06da` |

Hygiene check: all 4 repo TSVs use `https://github.com/` URLs; no local paths, emails, or file-URI links found in `tools/corpus/*.tsv` or `REMAINING.md`.

Stale items in `results.tsv`:
- Data row 2 (file line 3) records `225/225 tests`, which conflicts with `REMAINING.md` line 58 (`228/228 pass`).
- No rows exist yet for `5182e43`, `2dd946d` (`main`), `a0924a4` (Wave 2 Ultra Plus), `557d4f1` (Wave 3 Ultra 6), or any `val_round1` / `val_round2` / `val_round3` run.

## 3. Existing Stale Claims & Caveats in `REMAINING.md` (at `a0924a4`)

- **§1 line 9 vs §2 line 58**: `225/225 unit tests` contradicts `228/228 pass` (also `results.tsv` data row 2, file line 3, says `225/225`).
- **§1 lines 9–10, §2 line 15, §5 line 203, §6 line 212**: `work/merge` is no longer current (`main` is `2dd946d`; staging is `stage/wave2-ultra-plus` and `stage/redeye-w3-ultra-6`).
- **§3F.7 lines 144–145**: claims `pq.sh` and `gcj/` "still need porting from `wip/harness`"; both `tools/corpus/pq.sh` and `tools/corpus/gcj/` already exist on `a0924a4`.
- **§2 lines 19–28, 52–54 (macOS arm64)**: labeled as previous machine / not yet re-measured on Linux; keep clearly marked historical until Linux Dialogflow is measured. (No macOS-only absolute paths appear in `REMAINING.md` or `tools/corpus/*.tsv`; `/Library/Java/JavaVirtualMachines/*/Contents/Home` appears only as a cross-platform JDK discovery glob in harness scripts.)
- **§2 line 64 (`strict` parity)**: lists `Ternaries`, `WideJumps`, `WideJumpsTry` as 12 mismatches in 1,312; fixes `1b61ff5` (`Ternaries`) and `75b4254` (`WideJumps`/`WideJumpsTry`) are committed on `a0924a4` but unmeasured until re-run.
- **§2 line 69**: omits `val_round3.tsv` (`3ce453f`) from the "Not yet run" list.
- **§3F.1 line 133**: lists 4 remaining caveats on `a0924a4`:
  - `incbench.py` `JAVA_VERSION="1.8..."` parsing is **already fixed** on `a0924a4` (`06f9b4d`).
  - `corpus.py` (`write_cp_argfile` quoting/empty dir, `1.8` parse), `gcj/common.py` (`1.8` parse), and `gp-f` single-argv `cp` limit are still open on `a0924a4` and addressed on `557d4f1` (`51a7b0f`, `dbb5851`, `e21d068`).
  - `tools/corpus/gcj/sana.py` remains macOS `sample(1)`-only on both `a0924a4` and `557d4f1` (`dbb5851` adds Linux `perf` equivalent notes in its docstring only).
- **§3G line 150**: `emit/` is still present and no root `LICENSE` file exists on either `a0924a4` or `557d4f1`.
- **§6 lines 213–215**: still instructs porting `corpus.py ref` and the harness from `wip/harness` (already in `tools/`).
- **§6 lines 233–244**: states "None of these is in the list yet", though most listed candidates are now in `val_round1.tsv`, `val_round2.tsv`, or `val_round3.tsv` (only Elasticsearch, Spark, Hadoop, Helidon 4, JUnit 6 tests, AutoValue/Dagger tests, JavaFX, Bazel, Spring Boot, Gradle, AWS SDK v2, and the rest of Google SDK remain unlisted).

## 4. Checklist: Immediately After Wave 2 Ultra Plus (`a0924a4`) Passes

Update only with measured gate outputs:

- [ ] **Header (line 3)**: bump date and state summary from §3A to Wave 2 Ultra Plus (`a0924a4`) and actual `langserve` pin (if bumped; currently still `6bcdb06d`).
- [ ] **§1 table (lines 7–13)**: update `redeye` revision, unit test count (reconcile `225/225` vs `228/228`), corpus result, `main`/`stage/wave2-ultra-plus` rows, and `langserve` row.
- [ ] **§2 suites & corpus (lines 15–72; current 3A results in lines 41–69)**:
  - [ ] Replace/append measured `blood check`, `blood test` (including 2nd-run cache count), `blood build`, `tools/oracle.py`, `tools/parity.py` (CLI + worker + `--cross-check` + `--strict`), and 185-repo corpus numbers.
  - [ ] Re-verify `Ternaries`, `WideJumps`, `WideJumpsTry` (`1b61ff5`, `75b4254`) before clearing line 64.
  - [ ] Update `val_round1.tsv` line (65–68) with actual re-run results, and add `val_round3.tsv` (unrun, all `files compared = 0`) to line 69.
  - [ ] Keep Dialogflow (`gcj/`), `val_round2.tsv`, JUnit, Bazel/Maven/Gradle, AP-on, and Windows/macOS marked unrun unless actually executed.
- [ ] **§3B–§3F status markers** (only what Wave 2 `5182e43..a0924a4` actually landed — see `docs/merge-plan.md` and `docs/*-plan.md`):
  - [ ] §3B.1–§3B.5: record landed Lombok (`06a1110`, `8e9de3c`), AP gating + Half-B codec/gate/Java handler draft (`06a1110`, `92fbe07`, `cf4301d`, `83ab4d3`, `598d340`, `124fa04`, `8ca8e9b`), 3B.3 generator (`960472b`, `6645119`, `9bff0f3`), and native diags (`caa49e5`).
  - [ ] §3C.1–§3C.4: record JDK 17/21/24/25 gates (`4505e85`, `cfc9ab2`), Java 8–16 gating (`da3af47`), flags/module-path/charsets/JNI (`d7a8ce9`, `f0b01c1`, `cf18a5a`, `1692ccb`), `-Xlint`/`-Werror` (`e04e9e6`, `8dea281`), and new clean-room JDK 9/17/21/25 parity cases (`80b8fb1`, `7e14657`).
  - [ ] §3D & §3E & §3F: record worker/Bazel hardening (`9d6c9f5`, `a532128`, `193b261`, `c38b856`, `e4a9544`, `1e20aaf`), classfile/ZIP32 limits (`bc385d0`, `0529950`, `953c3f3`), scaling fixes (`770a65e`), `REDEYE_TRACE_RECHECK` helper (`1db0b44`), env kill switch (`b814fe3`, `7c7145f`), `compare_runs.py` (`faea442`), `diff_report.py` (`df1d37c`), and `incfuzz`/`incbench` Linux fixes (`06f9b4d`).
  - [ ] §3F.1 line 133: mark `incbench.py` `1.8` version parsing fixed (`06f9b4d`).
  - [ ] §3F.7 lines 144–145: remove stale claim that `pq.sh` and `gcj/` still need porting.
- [ ] **§6 (lines 213–244)**: remove stale `wip/harness` porting checkboxes and update the candidate table to reflect `val_round1.tsv`, `val_round2.tsv`, and `val_round3.tsv`.
- [ ] **`tools/corpus/results.tsv`**: append a new measured row for `a0924a4` (do not overwrite historical rows).

## 5. Checklist: Immediately After Wave 3 Ultra 6 (`557d4f1`) Passes

Update on top of the Wave 2 update, again only with measured outputs:

- [ ] **Header (line 3) & §1 table**: advance state to `557d4f1` (`stage/redeye-w3-ultra-6`) and record the exact `langserve` pin (if bumped; still `6bcdb06d` on `557d4f1`).
- [ ] **§2 suites & corpus**: append measured results for `557d4f1` (`blood check/test/build`, `oracle.py`, `parity.py`, 185 repos, plus any actually executed `val_round2.tsv`, `val_round3.tsv`, or Linux Dialogflow `gcj/` run; link `docs/val2-rd-runbook.md` and `docs/dialogflow-linux-runbook.md`).
- [ ] **§3B.1 (Lombok)**: record `@Getter`/`@Setter` `onMethod_` (`656fc6c`), `copyableAnnotations` / `addLombokGeneratedAnnotation = false` (`c609eaa`), `@Builder(setterPrefix)` / `@Accessors(makeFinal)` (`74a6946`), and `@Wither` test (`7b8bcf0`; see `docs/3b-lombok-pins-status.md`).
- [ ] **§3B.2 (Processors)**: record Half-B two-phase AP wiring across helper, live, CLI, and worker (`cca3f91`) and note remaining unverified real-processor runs.
- [ ] **§3B.3 / §3D / §3F refusals**: record serial lambda raw superinterfaces/diamond guard (`8c44476`), multiple local type annotations (`d65a0a0`), interface asserts and gated `--add-opens` (`2158937`), record-pattern / joined-switch fixes (`85c0abd`, `ec6bc64`, `f50628e`, `16a35eb`), and CLI unblocks/guards (`055da52`, `830607e`, `7671ece`, `7edc4ab`, `f542406`).
- [ ] **§3E (Speed)**: record `REDEYE_TRACE_RECHECK` wiring (`0b14374`), `want_trace` + `scale_bench.py` (`8ee5d74`), and Wave 3 perf commits (`cf5d8aa`, `d11d00b`, `4d78bf9`, `70c5dce`, `9abba6b`, `6f4d2b4`, `79e64bf`, `0f2bbf7`, `8c2205b`, `bea1210`, `c0793a7`, `b07236a`, `a8a81f8`). Record Linux Dialogflow CPU/instructions only after `pq.sh` actually runs.
- [ ] **§3F.1 line 133**: clear `1.8` version parsing (`51a7b0f`, `dbb5851`), `write_cp_argfile` quoting/empty-dir (`51a7b0f`, `e21d068`), and `gp-f` single-argv guard (`dbb5851`). Keep `sana.py` noted as macOS `sample(1)`-only (with Linux `perf` commands documented in its docstring).
- [ ] **§3F.7 / `tools/corpus/`**: note `corpus.py` `rd` accounting fixes (`112e433`), `compare_runs.py` timeout handling (`140751d`), and `gcj`/`pq.sh` Linux fixes (`dbb5851`, `a64f1d2`, `5075239`, `e21d068`).
- [ ] **§3G**: confirm `emit/` removal and `LICENSE` choice remain open (neither changed on `557d4f1`).
- [ ] **`tools/corpus/results.tsv`**: append a new measured row for `557d4f1` (and update `val_round3.tsv` `files compared` counts only after syncing/measuring those 10 repos).
