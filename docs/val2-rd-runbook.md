# Validation Round 2 (`val_round2`) `rd` Runbook

Concise operator guide for running [`tools/corpus/corpus.py`](../tools/corpus/corpus.py) `rd` against the 10-repository [`tools/corpus/val_round2.tsv`](../tools/corpus/val_round2.tsv) cohort, verifying results, appending to [`tools/corpus/results.tsv`](../tools/corpus/results.tsv), comparing runs with [`tools/corpus/compare_runs.py`](../tools/corpus/compare_runs.py), and triaging diffs.

> Reference baseline source: commit `de2af8b` (`docs/val2-ref-baseline.md`, prepared on `stage/wave2-ultra` `f0fae6c` with Temurin `24.0.2+12`, `1542` jars, `4184 / 8577` files, `5914` `.class` files).

## 1. Environment Variables

| Variable | Default | Notes |
|---|---|---|
| `REDEYE_WORK` | `$HOME/redeye-work` | Root for `repos/`, `empty/`, `corpus/cp`, and `corpus/out/<repo>/`. |
| `JAVA_HOME` | Auto-detected | `detect_java_home(min_release)` prefers JDK **24** when `min_release <= 24` (`~/.local-jdks/*`, `/Library/Java/JavaVirtualMachines/*`, `/usr/lib/jvm/*`), else the highest installed JDK `>= min_release`, then the highest installed JDK, then `javac` on `PATH`. Pin explicitly to Temurin `24.0.2+12` for apples-to-apples comparisons against the baseline. |
| `REDEYE_TRACE` | Set to `1` by `corpus.py rd` | Required for `[redeye] tier=...` and `-> Normal` stderr parsing. Do not unset. |

Verify the prerequisites exist under `$REDEYE_WORK`:

- `$REDEYE_WORK/corpus/cp` (shared deduplicated classpath; baseline used `1542` jars, `163740` bytes, SHA-1 prefix `0be8a031e5`, containing `lombok-1.18.48.jar`).
- `$REDEYE_WORK/corpus/out/<repo>/{ref.json,files,ref/}` for all 10 repos in `tools/corpus/val_round2.tsv`.

If missing on a fresh machine, run `sync`, `cp`, and `ref` first (all take `--tsv tools/corpus/val_round2.tsv`). Do **not** pass `--force` to `ref` when comparing against the existing JDK 24 baseline unless you intentionally want to regenerate references.

## 2. Exact `rd` Command

```bash
export REDEYE_WORK="${REDEYE_WORK:-$HOME/redeye-work}"
export JAVA_HOME="${JAVA_HOME:-$HOME/.local-jdks/jdk-24.0.2}"   # adjust to local Temurin 24.0.2+12

python3 tools/corpus/corpus.py rd \
  --tsv tools/corpus/val_round2.tsv \
  --exe "$REDEYE_EXE" \
  -j 4 \
  --json-out "$REDEYE_WORK/corpus/val_round2.json"
```

Targeted single-repo rerun (e.g. during triage):

```bash
python3 tools/corpus/corpus.py rd \
  --tsv tools/corpus/val_round2.tsv \
  --exe "$REDEYE_EXE" \
  --only cyclops \
  -j 1
```

What `corpus.py rd` executes per repo (`run_rd_one`):

```text
<exe> --verbose -nowarn -proc:none --release <ref.rel> @cp.arg -d <out>/rd @files
```

- Preflight-checks that `--exe` exists and is executable; rewrites `cp.arg` via `write_cp_argfile(..., empty_dir=empty_dir)` (quoting special chars and falling back to `empty_dir` if `cp` is empty).
- Uses `cwd=$REDEYE_WORK/corpus/out/<repo>`, timeout `600s` (on timeout sets `rc = None, timed_out = True, err = ""`, printed as `rc=TIMEOUT`), and `REDEYE_TRACE=1`.
- Deletes and recreates `$REDEYE_WORK/corpus/out/<repo>/rd/` on every run.
- Compares raw SHA-1 of every `.class` under `ref/` vs `rd/`:
  - `differ`: in `ref/` with missing or different bytes in `rd/`.
  - `extra`: in `rd/` only.
- Exits `0` if both `diff_repos` and `crashes` are empty, `1` otherwise (`sys.exit(1 if (diff_repos or crashes) else 0)`).

### `--json-out` Schema

Top-level object contains `summary` and `results` (on `2c6bb9a`; older revisions such as `a0924a4` lacked `summary.crashes`, `summary.crash_repos`, and `results[].timed_out`, set `rc=-9` on timeout, did not exclude crashes from `normal`/`hottest`/`mixed`/`identical`, and exited `1` only on `diff_repos`):

- `summary`: `hottest`, `hottest_identical`, `mixed`, `mixed_identical`, `normal`, `crashes`, `total_repos`, `files_native`, `files_javac`, `classes_differ`, `classes_extra`, `diff_repos`, `crash_repos`.
- `results[]`: `repo`, `rc` (`int | None`, `null` on timeout), `timed_out` (`bool`), `tier` (comma-joined `[redeye] tier=` lines excluding `reason=`), `files`, `classes`, `secs`, `differ`, `extra`, `diff_classes` (up to 10), `extra_classes` (up to 10), `files_native`, `files_javac`, `hottest`, `mixed`, `normal`, `identical` (`not is_crash and not diff and not extra`), `why` (last 130 chars of first `-> Normal` line).

## 3. Baseline Cohort & Expected Breakdown Notes

No prior `val_round2` `rd` row is checked into `tools/corpus/results.tsv` yet; the JDK 24 reference baseline (`de2af8b:docs/val2-ref-baseline.md`) defines the denominators:

| Repo | Rev (12) | `--release` | Compiled / Total | Classes | `val_round2.tsv` | Delta | Watch / Tier Notes |
|---|---|---:|---:|---:|---:|---:|---|
| `antlr4` | `f78555a0a232` | 17 | `203 / 400` | 245 | 203 | `0` | No Lombok/AP descriptors; `maven-plugin-annotations` in build file only. |
| `classgraph` | `eda8348735c4` | 21 | `91 / 170` | 104 | 36 | `+55` | **`+55` files vs TSV.** `61 / 91` compiled files import `org.jspecify.annotations`; no Lombok. Build files reference `error_prone_core`/`nullaway`/JMH AP (not run under `-proc:none`). |
| `commons-numbers` | `7c8d056cc193` | 17 | `90 / 90` | 134 | 90 | `0` | Round-1 clean `javac` compile; no Lombok/AP. |
| `cyclops` | `11cedae18b86` | 17 | `121 / 760` | 205 | 121 | `0` | **Watch Lombok tiering.** 333 repo-wide Lombok files; 3 compiled files still apply Lombok annotations (`Val.java`, `ExponentialBackofWaitStrategy.java`, `ThreadPools.java`). Passed `javac -proc:none` because `lombok-1.18.48.jar` is in `cp.arg` and no retained caller uses generated members. `lombok-1.18.48.jar` is in `LOMBOKS` (`cli/typed.blood`). |
| `freemarker` | `ba051dbe1c19` | 17 | `573 / 592` | 1114 | 573 | `0` | Large `--release 17` repo; no Lombok/AP. |
| `jcodec` | `4ba922aca445` | 17 | `972 / 983` | 1442 | 972 | `0` | Second-largest file count; no Lombok/AP. |
| `lucene` | `dadfd90b4401` | 21 | `543 / 3386` | 687 | 543 | `0` | **`--release 21`** (major `65`). Longest `ref` build (`11` rounds). Build files reference `errorprone`/JMH AP (not run under `-proc:none`). |
| `maven` | `0f78a423cac1` | 17 | `1124 / 1658` | 1428 | 1124 | `0` | **Largest repo (`1124` files).** Contains 2 `Processor` service descriptors (`DiIndexProcessor`, `MojoDescriptorProcessor`) and `DiIndexProcessor.java` in `files`, plus `javax.inject` (139), `maven-plugin-annotations` (86), `sisu` (10), `plexus` (5), and 1 string literal `"lombok.version"`. All run under `-proc:none`, so processors are not executed. |
| `woodstox` | `a0555bb5e59f` | 17 | `173 / 180` | 200 | 173 | `0` | No Lombok/AP. |
| `zxing` | `3554d829775c` | 17 | `294 / 358` | 355 | 294 | `0` | No Lombok/AP. |
| **Total** | | | **`4184 / 8577`** | **5914** | **4129** | **`+55`** | |

### Tier Classification & Expected Totals

- `is_crash`: `timed_out or rc != 0` → excluded from `Hottest`, `Mixed`, and `Normal`; sets `files_native = 0`, `files_javac = files`, `identical = False` (counted in `summary.crashes` and `summary.crash_repos`, and also in `summary.diff_repos` because `not identical`).
- Classification uses `last_tier` (the last `[redeye] tier=` line excluding `reason=`, handling double-tier fallback):
  - `Hottest`: `not is_crash` and `last_tier == "Hottest"` → `files_native = files`, `files_javac = 0`.
  - `Mixed`: `not is_crash` and `last_tier` starts with `"Hottest+"` → `files_javac = <k>` parsed after the last `=`, `files_native = files - k` (or `files_javac = files` if unparseable).
  - `Normal`: `not is_crash` and anything else → `files_native = 0`, `files_javac = files`.
- Healthy `val_round2` run checks:
  - `total_repos == 10`
  - `files_native + files_javac == 4184` (using the `de2af8b` baseline refs; verify `classgraph == 91`)
  - `classes_differ == 0`, `classes_extra == 0`, `repos_crash == 0`
  - Track `cyclops`, `maven`, `classgraph`, and `lucene` explicitly in `notes` if any lands in `Mixed` or `Normal` (record `why`).

## 4. Appending to `tools/corpus/results.tsv` (16 Columns)

`tools/corpus/results.tsv` is LF-terminated (with trailing newline, no CRLF) and has **16 tab-separated columns**. Do **not** alter the header or add a `cohort` column; tag `val_round2` in `notes` (no tabs inside `notes`).

| # | Column | Source / Rule |
|---:|---|---|
| 1 | `date` | `YYYY-MM-DD` (UTC run date) |
| 2 | `redeye_rev` | Short SHA or `<base>+<tag>` (e.g. `4b976dec` or `e1bcc95+3a`) |
| 3 | `langserve_rev` | Short SHA |
| 4 | `platform` | e.g. `linux-x86_64` |
| 5 | `jdk` | e.g. `24.0.2` |
| 6 | `repos_hottest` | Count with `rc == 0` and `hottest` |
| 7 | `repos_hottest_identical` | Count with `rc == 0`, `hottest`, and `identical` |
| 8 | `repos_mixed` | Count with `rc == 0` and `mixed` |
| 9 | `repos_mixed_identical` | Count with `rc == 0`, `mixed`, and `identical` |
| 10 | `repos_normal` | Count with `rc == 0` and `normal` (excludes crashes!) |
| 11 | `repos_crash` | Count with `timed_out or rc != 0` (on `2c6bb9a`, timeouts have `rc = null, timed_out = true`; older JSON from `a0924a4` used `rc == -9`) |
| 12 | `files_native` | `summary.files_native` |
| 13 | `files_javac` | `summary.files_javac` |
| 14 | `classes_differ` | `summary.classes_differ` |
| 15 | `classes_extra` | `summary.classes_extra` |
| 16 | `notes` | Start with `val_round2 (10 repos, <N> jars, 4184 files, 5914 classes); ...` (include `classgraph=91`, crashes/rc, `Normal` reasons, test summary) |

**Crash separation rule:** On `2c6bb9a` (since `112e433`), `corpus.py rd --json-out` excludes crashes and timeouts (`timed_out or rc != 0`) from `hottest`, `mixed`, `normal`, and `identical`, and emits `summary.crashes` and `summary.crash_repos` directly so `hottest + mixed + normal + crashes == total_repos`. Older revisions such as `a0924a4` lacked `crashes`, `crash_repos`, and `timed_out`, and defined `normal = not hottest and not mixed` without excluding `rc != 0`, so crashes without a `tier=Hottest*` line inflated `summary.normal`. The snippet below partitions explicitly by `not timed_out and rc == 0` vs `timed_out or rc != 0` so it works cleanly on both schemas and columns 6 + 8 + 10 + 11 sum to `10` (matching the existing `185`-repo rows: `126+40+18+1=185` and `124+43+18+0=185`).

Format a row safely with stdlib Python (no trailing whitespace or CRLF):

```bash
python3 - "$REDEYE_WORK/corpus/val_round2.json" \
  "2027-01-01" "<redeye_rev>" "<langserve_rev>" "linux-x86_64" "24.0.2" \
  "val_round2 (10 repos, 1542 jars, 4184 files, 5914 classes); <summary>" <<'PY'
import json, sys
path, date, rrev, lrev, plat, jdk, notes = sys.argv[1:]
assert "\t" not in notes and "\n" not in notes
d = json.load(open(path, encoding="utf-8"))
s, rs = d["summary"], d["results"]
is_ok = lambda r: not r.get("timed_out") and r["rc"] == 0
h   = sum(1 for r in rs if is_ok(r) and r["hottest"])
hi  = sum(1 for r in rs if is_ok(r) and r["hottest"] and r["identical"])
m   = sum(1 for r in rs if is_ok(r) and r["mixed"])
mi  = sum(1 for r in rs if is_ok(r) and r["mixed"] and r["identical"])
n   = sum(1 for r in rs if is_ok(r) and r["normal"])
cr  = sum(1 for r in rs if not is_ok(r))
assert h + m + n + cr == len(rs) == 10
row = [date, rrev, lrev, plat, jdk, h, hi, m, mi, n, cr,
       s["files_native"], s["files_javac"], s["classes_differ"], s["classes_extra"], notes]
print("\t".join(map(str, row)))
PY
```

Inspect the printed line, verify `awk -F'\t' '{print NF}'` is `16` across the file, then append to `tools/corpus/results.tsv`.

## 5. Comparing Runs with `compare_runs.py`

Compare two `val_round2` JSON reports (baseline vs candidate):

```bash
python3 tools/corpus/compare_runs.py \
  "$REDEYE_WORK/corpus/val_round2-base.json" \
  "$REDEYE_WORK/corpus/val_round2-cand.json" \
  --base-label base --cand-label cand \
  --show-unchanged \
  --out "$REDEYE_WORK/corpus/val_round2-diff.md" \
  --json-out "$REDEYE_WORK/corpus/val_round2-diff.json"
```

Useful flags:

- `--allow-regress`: exit `0` even when regressions are detected (default exits `1` on regressions, `2` on input errors).
- `--only repo1,repo2`: restrict comparison to a comma-separated subset.
- `--show-unchanged`: print the table of unchanged repos (otherwise summarized as a count).

What `compare_runs.py` flags as **REGRESS**:

- `differ` increases (or goes `0 -> >0`).
- `extra` increases (or goes `0 -> >0`).
- New crash or timeout (`rc == 0 -> timed_out or rc != 0`, timeout labeled for `timed_out == True` or legacy `rc == -9`).
- `lost-identical` (`identical == True -> False`).

Tier flips (`Hottest`/`Mixed`/`Normal`) and native/javac file shifts without correctness regression are reported under **Tier Flips & Coverage Shifts** (`TIER-FLIP` / `SHIFT`). Since `b167ce3`, `compare_runs.py` assigns `tier_kind = "Crash"` and `identical = False` when `timed_out or rc != 0` (when explicit `hottest`/`mixed`/`normal` flags are not set `true`, as on `corpus.py` since `112e433`), so `hottest`/`mixed`/`normal` and `crashes` stay disjoint like `results.tsv`.

## 6. Triaging `differ > 0`, `extra > 0`, or Crashes

1. **Inspect the JSON record first** for `rc`, `timed_out`, `tier`, `files_native`, `files_javac`, `diff_classes`, `extra_classes`, and `why`.
2. **Crashes (`rc != 0`) / timeouts (`timed_out == true`, `rc == null`; legacy `rc == -9`):** rerun the single repo with `--only <repo> -j 1` and capture stderr directly (note `corpus.py` discards stderr on timeout and only retains the first `-> Normal` line's last 130 chars in `why`).
   - Remember: when a repo crashes partway through, missing `.class` files in `rd/` are counted in `differ` against `ref/` (as seen historically on `vavr rc=101`). Fix the crash before chasing downstream diffs.
3. **Class diffs (`differ > 0`):** run [`tools/corpus/diff_report.py`](../tools/corpus/diff_report.py) (uses `javap -v -p`; never invokes `javac` or `redeye`):
   ```bash
   python3 tools/corpus/diff_report.py <repo> \
     --max-classes 20 \
     --json-out "$REDEYE_WORK/corpus/<repo>-diff.json"
   ```
   Optional filters: `--only <substr>`, `--top <N>`, `--context <N>`, `--max-diff-lines <N>` (`0` for summary only), `--keep-meta`, or explicit `--ref <dir> --rd <dir>`.
4. **Check reference metadata if counts look surprising:** inspect `$REDEYE_WORK/corpus/out/<repo>/{ref.json,files,cp.arg,javac.log}` (remember `javac.log` only holds the last failing `make_ref` round; `classgraph` compiles `91` files vs `36` in `val_round2.tsv`).
5. **Check tier/fallback causes:** for `cyclops` (3 Lombok-annotated compiled files) or `maven` (2 processor descriptors + `DiIndexProcessor.java`), confirm `-proc:none` was honored and check whether any `Hottest+javac=<k>` fallback masked or exposed a codegen difference.
6. **Clean-room rule:** never inspect, port, or recall `javac`/OpenJDK source (GPL) while triaging diffs. Derive minimal standalone reproducers from `javap` output and the Java/JVM specifications only.
