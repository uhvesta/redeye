# Wave 2 Ultra + Wave 3 Integration Plan (`redeye`)

> **Status:** Read-only audit and integration plan (pure-authoring only).
> Blood code on `stage/wave2-ultra-plus`, `stage/redeye-w3-ultra-6`, and `fix/3c-lint-redeye-wire` is **UNCOMPILED / UNRUN** under the authoring freeze.
> `package.lock`, `cli/package.blood`, and `gen/package.blood` remain pinned to `langserve` `6bcdb06daf1e3a1103b52c20d5759c4d2e71dfe8` until the cross-repo gate below clears.

---

## 1. Snapshot Refs & Ancestry Audit

| Ref / Branch | Full SHA | Relation to Preceding Ref |
| --- | --- | --- |
| `origin/main` | `5182e436d25fa850d1a9744929a4d786e555cd39` | Pushed baseline |
| `main` | `2dd946dcf86f15fc0418232f5cb6c9c6644051b7` | `0` behind / `3` ahead of `origin/main` (merge-base `5182e43`) |
| `stage/wave2-ultra-plus` | `a0924a455c1cba4e034d5a4c10c9174854fae50b` | `0` behind / `199` ahead of `main` (`202` ahead of `origin/main`) |
| `stage/redeye-w3-ultra-6` | `557d4f17a52add21716553901251c5ed3228abbc` | `0` behind / `109` ahead of `a0924a4` (`308` ahead of `main`) |
| `fix/3c-lint-redeye-wire` | `63ba8eb534535a55db5b22511b12a9d3403ec890` | Branched from `f0fae6c` (`stage/wave2-ultra`); **gated** on `langserve` `802db7e6`+ |

### Merge-Base & Divergence Matrix

| Left | Right | Merge-Base | Left / Right Commits |
| --- | --- | --- | --- |
| `origin/main` (`5182e43`) | `main` (`2dd946d`) | `5182e43` | `0 / 3` |
| `origin/main` (`5182e43`) | `stage/wave2-ultra-plus` (`a0924a4`) | `5182e43` | `0 / 202` |
| `main` (`2dd946d`) | `stage/wave2-ultra-plus` (`a0924a4`) | `2dd946d` | `0 / 199` |
| `origin/main` (`5182e43`) | `stage/redeye-w3-ultra-6` (`557d4f1`) | `5182e43` | `0 / 311` |
| `main` (`2dd946d`) | `stage/redeye-w3-ultra-6` (`557d4f1`) | `2dd946d` | `0 / 308` |
| `stage/wave2-ultra-plus` (`a0924a4`) | `stage/redeye-w3-ultra-6` (`557d4f1`) | `a0924a4` | `0 / 109` |
| `origin/main` (`5182e43`) | `fix/3c-lint-redeye-wire` (`63ba8eb`) | `5182e43` | `0 / 187` |
| `main` (`2dd946d`) | `fix/3c-lint-redeye-wire` (`63ba8eb`) | `2dd946d` | `0 / 184` |
| `stage/wave2-ultra-plus` (`a0924a4`) | `fix/3c-lint-redeye-wire` (`63ba8eb`) | `f0fae6c` | `16 / 1` |
| `stage/redeye-w3-ultra-6` (`557d4f1`) | `fix/3c-lint-redeye-wire` (`63ba8eb`) | `f0fae6c` | `125 / 1` |

### Diff Shortstat Summary

- `5182e43..2dd946d`: 1 file changed, 18 insertions(+)
- `2dd946d..a0924a4`: 318 files changed, 50,087 insertions(+), 1,682 deletions(-)
- `5182e43..a0924a4`: 319 files changed, 50,105 insertions(+), 1,682 deletions(-)
- `a0924a4..557d4f1`: 107 files changed, 16,600 insertions(+), 849 deletions(-)
- `5182e43..557d4f1`: 390 files changed, 66,481 insertions(+), 2,307 deletions(-)
- `f0fae6c..63ba8eb`: 3 files changed, 107 insertions(+), 20 deletions(-)

Recent `stage/redeye-w3-ultra-6` additions beyond `docs/wave3-merge-inventory.md` (`bee282a`):

- `4b976de`: Merge `fix/3e-redeye-recpat-audit` (`8ce77ed`, `gen/pattern_flow_tests.blood`)
- `0cc80c4`: Merge `140751d` (`tools/corpus/compare_runs.py`, `tools/corpus/corpus.py`, `tools/corpus/test_compare_runs.py`, `tools/corpus/test_corpus_rd_accounting.py`)
- `557d4f1`: Merge `a6e542b` (`docs/val2-rd-runbook.md`)

---

## 2. Read-Only `git merge-tree --write-tree` Checks

All six read-only merge-tree checks exited `0` with **zero textual conflicts**:

| Merge Pair | Exit | Resulting Tree SHA | Notes |
| --- | --- | --- | --- |
| `origin/main` + `a0924a4` | `0` | `0b6f28f677c254bd1abf22ce59b1c4174af7921c` | Fast-forward |
| `main` + `a0924a4` | `0` | `0b6f28f677c254bd1abf22ce59b1c4174af7921c` | Fast-forward |
| `a0924a4` + `557d4f1` | `0` | `edfeeb8f9beb1f647212c1f44e95b64092e4b30e` | Fast-forward |
| `main` + `557d4f1` | `0` | `edfeeb8f9beb1f647212c1f44e95b64092e4b30e` | Fast-forward |
| `a0924a4` + `63ba8eb` | `0` | `ae6f470593605cd304244296b3e9b21ce379827c` | Clean 3-way merge (gated on `langserve` bump) |
| `557d4f1` + `63ba8eb` | `0` | `054f4e7c68b60378a8116a2903cf38744176d2dd` | Clean 3-way merge (gated on `langserve` bump) |

---

## 3. Conflict & Semantic Overlap Audit

### `REMAINING.md` and `tools/corpus/results.tsv`

Both files exist at `5182e43` and `557d4f1`, and `git diff --stat` is **empty** for both files across `5182e43..2dd946d`, `2dd946d..a0924a4`, `a0924a4..557d4f1`, and `f0fae6c..63ba8eb`. Neither file conflicts.

### Overlapping Files Between Wave 3 (`a0924a4..557d4f1`) and `fix/3c-lint-redeye-wire` (`f0fae6c..63ba8eb`)

`f0fae6c..a0924a4` has **zero** file overlap with `f0fae6c..63ba8eb`.

`a0924a4..557d4f1` and `f0fae6c..63ba8eb` both touch three files, all with disjoint hunks:

1. `cli/lint.blood`
   - `557d4f1` edits `module_flags_refused` (lines 522–534: accepts `--module-version` >= 9).
   - `63ba8eb` edits `lint_native` (enables 7 tested wave3 `-Xlint` categories) and `lint_order_unsure` (delegates to `langserve.java_lint_order_unsure(files, text)`).
2. `cli/lint_tests.blood`
   - `557d4f1` updates `mod_ver_paths` and appends the `--module-version` unit test (lines 335–375).
   - `63ba8eb` updates `make_lint_file` (line 30, adds `early: []`), refusal assertions (lines 79–86), and wave3 lint unit tests (lines 216–295).
3. `cli/typed.blood`
   - `557d4f1` adds `recheck_trace` wiring, `typed_out_dir_fatal`, and shifts line numbers.
   - `63ba8eb` updates both `lint_order_unsure` call sites in the merged tree (`054f4e7c`):
     - `Target.compile` line 1251: `langserve.java_lint_order_unsure(lints.view_of(), sources.view_of())` (`sources` is in scope as `Vec<(u32, Vec<u8>)>` from line 1138).
     - `compile_modular_with` line 1701: `langserve.java_lint_order_unsure(lints.view_of(), texts.view_of())` (`texts` is populated alongside `lints`).

### Post-Bump Compile Issue Found (Must Fix With Pin Bump)

- `cli/lint_preview_fix_tests.blood:10` (present on both `a0924a4` and `557d4f1`) constructs:
  ```blood
  langserve.JLintFile { out, notes, classes: [], steps: [], unsure: "" }
  ```
  It omits `early: []`. `fix/3c-lint-redeye-wire` (`63ba8eb`) only updated `cli/lint_tests.blood:30` and did **not** update `cli/lint_preview_fix_tests.blood:10`. When bumping `langserve` to `stage/ls-wave3-preview` (`802db7e6`) or later (which adds `JLintFile.early`), add `early: []` to `cli/lint_preview_fix_tests.blood:10`.

All other `JLintFile` constructions in `557d4f1` (`cli/typed.blood:972,1407,1624` and `cli/typed_key_fix_tests.blood:31`) use `langserve.JLintFile {}`.

### Optional Post-Bump Follow-Up

- `cli/typed.blood:1338–1354` (in `557d4f1`) defines `recheck_unresolved_names()` returning an empty `Map.new()`, with a note stating `langserve` `6bcdb06d` lacks `Workspace.java_class_name(l, s, k)` (see also `cli/recheck_trace.blood:7,14,172`). Once the pin includes `langserve` `5b04ea94` or later, `recheck_unresolved_names()` can optionally be wired to resolve class keys to binary names.

---

## 4. Exact Merge Order

### Phase A — Pinned to `langserve` `6bcdb06d` (no pin bump required)

1. Push or verify local `main` (`2dd946d`, 3 commits ahead of `origin/main` `5182e43`).
2. Fast-forward `main` to `stage/wave2-ultra-plus` (`a0924a4`, +199 commits; clean FF, tree `0b6f28f6`).
   - Optionally verify Wave 2 Ultra before advancing to Wave 3.
3. Fast-forward `main` to `stage/redeye-w3-ultra-6` (`557d4f1`, +109 commits over `a0924a4`; clean FF, tree `edfeeb8f`).
   - Do **not** merge `fix/3c-lint-redeye-wire` (`63ba8eb`) during Phase A.

### Phase B — Gated on Verified `langserve` Wave 3/4 `main` Commit (`802db7e6`+)

4. Bump `langserve` / `java_frontend` pins and `blake3:` hashes (see Section 5).
5. Merge `fix/3c-lint-redeye-wire` (`63ba8eb`) onto `557d4f1` (clean 3-way merge, tree `054f4e7c` before the pin-bump edit).
6. Update `cli/lint_preview_fix_tests.blood:10` to include `early: []`.
7. Optionally wire `recheck_unresolved_names()` in `cli/typed.blood` if the new `langserve` pin includes `5b04ea94`.
8. Run post-freeze verification (Section 7) and only then advance/push `main`.

---

## 5. Pin-Bump Checklist (`langserve` `6bcdb06d` -> new `main` SHA)

`package.lock`, `cli/package.blood`, and `gen/package.blood` are **byte-identical** across `5182e43`, `2dd946d`, `a0924a4`, `557d4f1`, and `63ba8eb`.

> **Hash format note:** `package.lock` uses **`blake3:`** content hashes, **not** `sha256`. Do not replace them with SHA-256 digests; let the Blood package manager regenerate them or compute the exact `blake3:` values expected by Blood `v0.0.25`.

Exact lines to update when bumping `langserve` to `<NEW_LANGSERVE_SHA>`:

- [ ] `cli/package.blood:9` — `langserve` (`path: "engine"`):
  - Current: `rev: "6bcdb06daf1e3a1103b52c20d5759c4d2e71dfe8"`
  - Change `rev` to `<NEW_LANGSERVE_SHA>`.
- [ ] `cli/package.blood:14` — `java_frontend` (`path: "java_frontend"`):
  - Current: `rev: "6bcdb06daf1e3a1103b52c20d5759c4d2e71dfe8"`
  - Change `rev` to `<NEW_LANGSERVE_SHA>`.
- [ ] `gen/package.blood:7` — `langserve` (`path: "engine"`):
  - Current: `rev: "6bcdb06daf1e3a1103b52c20d5759c4d2e71dfe8"`
  - Change `rev` to `<NEW_LANGSERVE_SHA>`.
- [ ] `package.lock:7-8` — `java_frontend` (`path: "java_frontend"`):
  - Current commit: `"6bcdb06daf1e3a1103b52c20d5759c4d2e71dfe8"`
  - Current hash: `"blake3:a979423673e18b2c8611e9ae21895e082e85e85a04a23691716de8bd826b2320"`
  - Update both `commit` and `hash` (`blake3:...`).
- [ ] `package.lock:18-19` — `langserve` (`path: "engine"`):
  - Current commit: `"6bcdb06daf1e3a1103b52c20d5759c4d2e71dfe8"`
  - Current hash: `"blake3:3ec4902c933c11030d38ac7822425a45246be6ec54508c1770f1ddabcd40512d"`
  - Update both `commit` and `hash` (`blake3:...`).
- [ ] Leave `package.lock:25-53` (`regex`, `toml`, `walk`, pinned to `anomalyco/blood.git` tag `v0.0.25` / `427981f4d5a53da52eaa1f70b75170bd23c2de46`) unchanged unless Blood itself is upgraded.
- [ ] Confirm `cli/lint_preview_fix_tests.blood:10` includes `early: []` when bumping to `802db7e6`+.
- [ ] Update stale `6bcdb06d` doc comment in `cli/typed.blood:1340` (and `cli/lint.blood` if pin exceeds `802db7e6`).

---

## 6. Leak-Scan Summary

Scanned added lines in `5182e43..a0924a4`, `a0924a4..557d4f1`, and `f0fae6c..63ba8eb` for local paths, file URI links, emails, and secret/token patterns (excluding `Gen\.secret|g\.secret`):

| Range | `Gen.secret` / `g.secret` Skipped | Other Secrets | Real Local Paths / Emails | Benign Matches |
| --- | --- | --- | --- | --- |
| `5182e43..a0924a4` | `1` | `0` | `0` | Synthetic POSIX home and Windows drive path test fixtures, `~/redeye-work` env defaults (`tools/corpus/diff_report.py`, `tools/oss_junit_test.py`), JDK release, home, and version doc comment, Java `@` annotations / paramfile fixtures |
| `a0924a4..557d4f1` | `3` | `0` | `0` | `$HOME/redeye-work` env defaults (`docs/dialogflow-linux-runbook.md`, `docs/val2-rd-runbook.md`), `SuppressWarnings` template string in `cli/lombok.blood` |
| `f0fae6c..63ba8eb` | `0` | `0` | `0` | None |

---

## 7. Verification Commands (Post-Freeze Only)

Do **not** execute `blood`, `bb.sh`, `javac`, or `redeye` during pure-authoring sessions. Once the authoring freeze ends, run in order:

```sh
# 1. Pure Python unit tests (no Blood / javac required)
python3 -m unittest tools/corpus/test_compare_runs.py \
                    tools/corpus/test_corpus_rd_accounting.py \
                    tools/corpus/test_harness_utils.py \
                    tools/corpus/test_scale_bench.py \
                    tools/harness/test_incfuzz_utils.py

# 2. Blood workspace tests (Phase A at 6bcdb06d, and again after Phase B pin bump)
blood test

# 3. Build CLI binary and run Python integration/parity suites
blood build
python3 tools/flags_test.py
python3 tools/test_bazel_worker.py
python3 tools/test_ap_parity.py
python3 tools/test_diag_stream_contract.py
python3 tools/test_diff_report.py
python3 tools/test_redeye_rules_runfiles.py
python3 tools/parity.py
```

After Phase B bumps `package.lock`, `cli/package.blood`, and `gen/package.blood`, also verify `cli/lint_tests.blood` and `cli/lint_preview_fix_tests.blood` pass under `blood test`, and run `tools/corpus/corpus.py` checks per `docs/val2-rd-runbook.md` when comparing corpus runs.
