# Wave 2 / Wave 3 / Wave 4 Merge Inventory

> **Status:** Pure-authoring snapshot. All Blood code listed below is **UNCOMPILED / UNRUN** unless already merged into `main`. `redeye` `package.lock` remains pinned to `langserve` `6bcdb06d` until `langserve` Wave 3/4 lands and is verified.

---

## 1. `redeye` Merge Stack & Order

Recommended integration path (strictly in order):

```text
main (2dd946d)
  -> stage/wave2-ultra (f0fae6c)
  -> stage/wave2-ultra-plus (a0924a4)
  -> stage/wave3-preview (d5c6879)          # merges stage/step2b, stage/perf-wave3-all, stage/lombok-3b
  -> stage/wave3-preview-plus (12c4941)     # merges val3 jdk21-24, hotspot-sec-2, refusals-b1, lombok-gaps
  -> stage/redeye-w3-ultra (412100a)        # merges stage/gen-refusals-all
  -> stage/redeye-w3-ultra-2 (4119b00)      # merges fix/3e-redeye-w3-drift-audit, fix/3e-df-bundle
  -> stage/redeye-w3-ultra-3 (44ca422)      # merges stage/redeye-recpat-all, fix/3e-gcj-hygiene, fix/3b-lombok-wither-hygiene
  -> stage/redeye-w3-ultra-4 (12010fc+)     # merges fix/3e-redeye-w3-genref-audit (906ba6f) + this inventory
  -> [GATE: bump package.lock to verified langserve Wave 3/4 SHA]
  -> fix/3c-lint-redeye-wire (63ba8eb)      # branched from f0fae6c; requires langserve java_lint_order_unsure
```

### Key `redeye` Staged Branches (all SHAs verified via `git log -n 5`)

| Branch | Tip SHA | Base / Inputs | Status in `w3-ultra-4` | Notes |
| --- | --- | --- | --- | --- |
| `main` | `2dd946d` | `63cf9fa` | Included | Baseline (`GenericTypeOverload` parity case) |
| `stage/wave2-ultra` | `f0fae6c` | `main` (`2dd946d`) | Included | Wave 2 rollup + `RedeyeHelper` option test alignment |
| `stage/wave2-ultra-plus` | `a0924a4` | `stage/wave2-ultra` (`f0fae6c`) | Included | Adds `fix/3a-widejumps-fix`, `fix/3f-incfuzz-linux-fixes`, `fix/3f-compare-runs-tool`, `fix/val3-parity-jdk25`, `fix/val3-candidates` |
| `stage/step2b` | `08ee56b` | `f0fae6c` (diverges from `a0924a4`) | Included (via `d5c6879`) | Step 2B batch (`fix/3b-wire-halfb`, `fix/3c-module-version-unblock`, `fix/3c-stale-cli-refusals`, `fix/3e-wire-recheck-trace`, `fix/3f-harness-tail`, `fix/3c-worker-dir-mod-parity`, `fix/3c-java22-25-guards`, `fix/3e-headspot-parity-case`, `fix/3e1-want-trace-on-ultra`, `fix/3c-options-lint-order`) |
| `stage/perf-wave3` | `8456b9c` | `f0fae6c` | Included (via `3812595`) | Perf Wave 3 hotspots (`rd-subset`, `rd-gen-helpers`, `finish`, `imported`, `enum-memo`, `steady-once`) |
| `stage/perf-wave3-plus7` | `767d423` | `stage/perf-wave3` (`8456b9c`) | Included (via `3812595`) | Adds `c0793a7` (`preload_classes`) and `fix/3e-hotspot-reader` |
| `stage/perf-wave3-all` | `3812595` | `stage/perf-wave3-plus7` (`767d423`) | Included (via `d5c6879`) | Adds `b07236a`, `fix/3e-hotspots-1-3-8`, `fix/3e-hotspot-secondary` |
| `stage/lombok-3b` | `56517bc` | `f0fae6c` | Included (via `d5c6879`) | Adds `onmethod`, `copyable`, `pins-audit` |
| `stage/wave3-preview` | `d5c6879` | `a0924a4` + `08ee56b` + `3812595` + `56517bc` | Included | Wave 3 preview integration |
| `stage/wave3-preview-plus` | `12c4941` | `stage/wave3-preview` (`d5c6879`) | Included | Merges `fix/val3-parity-jdk21-24` (`9aceff7`), `fix/3e-hotspot-secondary-2` (`a8a81f8`), `fix/3d-refusals-batch1` (`2158937`), `fix/3b-lombok-gaps-impl` (`74a6946`) |
| `stage/gen-refusals-all` | `4804afe` | `stage/wave2-ultra-plus` (`a0924a4`) | Included (via `412100a`) | Merges `fix/3d-refusal-serial-lambda`, `fix/3d-refusal-local-type-anno`, `fix/3d-refusal-record-pattern` |
| `stage/redeye-w3-ultra` | `412100a` | `stage/wave3-preview-plus` + `stage/gen-refusals-all` | Included | Wave 3 ultra rollup 1 |
| `stage/redeye-w3-ultra-2` | `4119b00` | `stage/redeye-w3-ultra` (`412100a`) | Included | Merges `fix/3e-redeye-w3-drift-audit` (`1a6c948`) and `fix/3e-df-bundle` (`9c685e4`) |
| `stage/redeye-recpat-all` | `c39ddf5` | `85c0abd` (`f0fae6c` + 3D #3) | Included (via `8217ace`) | Merges `fix/3d-recpat-init-open-close`, `fix/3d-recpat-finally-twr`, `fix/3d-recpat-hoisted-share` (`16a35eb`) |
| `stage/redeye-w3-ultra-3` | `44ca422` | `stage/redeye-w3-ultra-2` (`4119b00`) | Included | Merges `stage/redeye-recpat-all` (`c39ddf5`), `fix/3e-gcj-hygiene` (`e21d068`), `fix/3b-lombok-wither-hygiene` (`7b8bcf0`) |
| `stage/redeye-w3-ultra-4` | `12010fc` (merge tip) | `stage/redeye-w3-ultra-3` (`44ca422`) | **HEAD** | Merges `fix/3e-redeye-w3-genref-audit` (`906ba6f`) fixing `gen/serial_generic_tests.blood:21` `src.clone()`; `package.lock` untouched at `6bcdb06d` |

### `redeye` Audit & Gated Branches

| Branch | Tip SHA | Merged into `w3-ultra-4`? | Notes |
| --- | --- | --- | --- |
| `fix/3e-redeye-w3-stdlib` | `1a6c948` | Yes | Static Blood 0.0.25 move/view-escape fixes on `stage/wave3-preview` |
| `fix/3e-redeye-w3-drift-audit` | `1a6c948` | Yes | Same commit as `fix/3e-redeye-w3-stdlib` |
| `fix/3e-redeye-w3-plus-audit` | `12c4941` | Yes | Points to `stage/wave3-preview-plus` |
| `fix/3e-redeye-recpat-audit` | `c39ddf5` | Yes | Points to `stage/redeye-recpat-all` |
| `fix/3e-redeye-w3-genref-audit` | `906ba6f` | Yes (`12010fc`) | `src.clone()` in `sg_expect_refused` (`gen/serial_generic_tests.blood:21`) |
| `fix/3e-gcj-hygiene` | `e21d068` | Yes (`f3a1ca6`) | Strip CR in `write_cp_argfile`, skip `module-info.java` in `mk.py` |
| `fix/3b-lombok-wither-hygiene` | `7b8bcf0` | Yes (`44ca422`) | Tests intentional `@Wither` `wants(f, "lombok.With")` check |
| `fix/3c-lint-redeye-wire` | `63ba8eb` | **No — GATED** | Branched from `f0fae6c`. Enables 7 `-Xlint` categories & delegates `lint_order_unsure` to `langserve.java_lint_order_unsure`. Merge **only after** `package.lock` bumps to `langserve` `stage/ls-wave3-preview` (`802db7e6`) or later. |

---

## 2. `langserve` Merge Stack & Order

Recommended integration path (strictly in order):

```text
main (6bcdb06d)
  -> fix/ls-wave2b-master (26077434)        # 253 commits ahead of 6bcdb06d; NOT a descendant of work/wave2 (233db8e2)
  -> Cluster A–G branches                   # at snapshot: B (d42bca4f), D (b7eb4e3c), F (bdb3fc4f) committed; A/C/E/G at 26077434
  -> stage/ls-wave3-preview (802db7e6)      # branched from f814905d (2 commits before 26077434)
  -> stage/ls-wave4-preview (a206dc77)      # adds modimport-parser-neg, lombok-val-sites, lint-more-tests2
  -> stage/ls-wave4-fixed (025e1cfc)        # adds w3-drift-audit, lint-lossy-fix
  -> stage/ls-wave4-ready (81cc32b6)        # adds w4-pre-audit, mod_graph pkg_h fix
  -> stage/ls-wave4-ultimate (d3069233)     # merges fix/3d-ls-mref-raw-owner (brings 26077434) + fix/3c-modimport-jar-audit
  -> [PENDING] merge Cluster A–G tips (currently B: d42bca4f, D: b7eb4e3c, F: bdb3fc4f)
```

> **Ancestry note:** `26077434` (`fix/ls-wave2b-master`) is **not** an ancestor of `stage/ls-wave3-preview`, `stage/ls-wave4-preview`, `stage/ls-wave4-fixed`, or `stage/ls-wave4-ready` (their merge-base with `26077434` is `f814905d`). It enters `stage/ls-wave4-ultimate` via merge `c284b923` (`fix/3d-ls-mref-raw-owner`).

### Key `langserve` Staged & Wave Branches (all SHAs verified via `git log -n 5`)

| Branch | Tip SHA | Base / Inputs | Status in `ls-wave4-ultimate` | Notes |
| --- | --- | --- | --- | --- |
| `main` | `6bcdb06d` | `736296a4` | Included | 3A complete (572/572 java tests pass); current `redeye` `package.lock` pin |
| `work/wave2` | `233db8e2` | `41757d2a` (`fix/ls-wave2-all-triage`) | Not an ancestor of `26077434` | Prior Wave 2 branch; verify no unique unported commits remain |
| `fix/ls-wave2b-ultimate` | `e0678b76` | `fix/ls-wave2b-pr4` (`b80e8e0a`) | Included (via `stage/ls-wave3-preview`) | Memo bounds + prim-pat deferred |
| `fix/ls-wave2b-master` | `26077434` | `e0cadfcf` / `f814905d` | Included (via `c284b923`) | Wave 2B master check-error fixes |
| `fix/ls-w2bm-java-slices-audit` | `9eb97736` | `09907f97` | Pre-`f814905d` side branch | Drops invalid move on read param in `lombok_zip_edge_tests` |
| `fix/ls-w2bm-check-fixes-a` | `c33e389e` | `09907f97` | Pre-`f814905d` side branch | Earlier wave2b check-error fixes |
| `stage/ls-wave3-preview` | `802db7e6` | `f814905d` | Included | Merges `fix/3e1-repeat-edge-on-w2b` (`0a0dc080`), `fix/3e3-scaling2-on-wave2b` (`de4f36de`), `fix/3c-java-lint-more-checked` (`f57856cd`), `fix/3c-modimport-part2` (`010defc0`) |
| `stage/ls-wave4-preview` | `a206dc77` | `stage/ls-wave3-preview` (`802db7e6`) | Included | Merges `fix/3c-modimport-parser-neg` (`a0a2e18a`), `fix/3b-lombok-val-sites` (`e8439fa1`), `fix/3c-java-lint-more-tests2` (`50c3d42c`) |
| `stage/ls-wave4-fixed` | `025e1cfc` | `stage/ls-wave4-preview` (`a206dc77`) | Included | Merges `fix/3e-ls-w3-drift-audit` (`c94af83f`) and `fix/3c-java-lint-lossy-fix` (`4fee7daa`) |
| `stage/ls-wave4-ready` | `81cc32b6` | `stage/ls-wave4-fixed` (`025e1cfc`) | Included | Merges `fix/3e-ls-w4-pre-audit` (`9f8b880a`) + `mod_graph` `pkg_h` fix (`81cc32b6`) |
| `stage/ls-wave4-ultimate` | `d3069233` | `stage/ls-wave4-ready` (`81cc32b6`) | **HEAD** | Merges `fix/3d-ls-mref-raw-owner` (`17286b19`, bringing `26077434`) and `fix/3c-modimport-jar-audit` (`b8ea916c`); 43 commits ahead of `26077434` |

### `langserve` Cluster A–G Branches (based on `26077434`)

| Cluster Branch | Tip SHA | Ahead of `26077434`? | Merged into `ls-wave4-ultimate`? | Summary |
| --- | --- | --- | --- | --- |
| `fix/w2bm-cluster-a-relgates` | `26077434` | No (at base) | N/A | Relgates slot (no commits yet) |
| `fix/w2bm-cluster-b-lint` | `d42bca4f` | **Yes (1 commit)** | **No** | Resolves Cluster B lint and paths test failures |
| `fix/w2bm-cluster-c-switch` | `26077434` | No (at base) | N/A | Switch slot (no commits yet) |
| `fix/w2bm-cluster-d-overrides` | `b7eb4e3c` | **Yes (1 commit)** | **No** | Override, private-vs-abstract, and erasure-clash JLS fixes (`java_decl.blood`, `java_decl_fixes_c_tests.blood`) |
| `fix/w2bm-cluster-e-throws` | `26077434` | No (at base) | N/A | Throws slot (no commits yet) |
| `fix/w2bm-cluster-f-lambda-expr` | `bdb3fc4f` | **Yes (1 commit)** | **No** | Resolves 8 Cluster F lambda/const/ex/infer/solve/over failures |
| `fix/w2bm-cluster-g-attr-memo` | `26077434` | No (at base) | N/A | Attr-memo slot (no commits yet) |

---

## 3. Verification & Land Order Checklist

1. **In `langserve`:** Complete/confirm remaining Cluster A–G fixes; merge `fix/w2bm-cluster-b-lint` (`d42bca4f`), `fix/w2bm-cluster-d-overrides` (`b7eb4e3c`), `fix/w2bm-cluster-f-lambda-expr` (`bdb3fc4f`), and any subsequent cluster tips onto `stage/ls-wave4-ultimate` (`d3069233`). Compile and test with Blood once the authoring freeze ends.
2. **In `redeye`:** Keep `stage/redeye-w3-ultra-4` (`12010fc` + this doc) pinned to `langserve` `6bcdb06d` until step 1 passes verification.
3. **Cross-repo gate:** Bump `redeye/package.lock` to the verified `langserve` Wave 3/4 commit (must be `802db7e6` / `d3069233` or later), then merge `fix/3c-lint-redeye-wire` (`63ba8eb`) onto `stage/redeye-w3-ultra-4` (resolving any drift with `cli/lint.blood` / `cli/typed.blood`).
4. **Deferred check:** Confirm `fix/ls-w2bm-java-slices-audit` (`9eb97736`), `fix/ls-w2bm-check-fixes-a` (`c33e389e`), and `work/wave2` (`233db8e2`) contain no unported fixes before pruning old branches.
