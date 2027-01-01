# `incfuzz.py` / `incbench.py` Linux Runbook

Concise operational runbook for running [`tools/harness/incfuzz.py`](../tools/harness/incfuzz.py) and [`tools/harness/incbench.py`](../tools/harness/incbench.py) on Linux against `stage/redeye-w3-plus2` (`6d41c6b5`, which already includes harness hardening commit `06f9b4d2`).

> **Note:** Written from static inspection of the harness scripts and corpus metadata. No fuzz runs or builds were executed when authoring this document.

## Script Paths

- Fuzzer: `tools/harness/incfuzz.py EXE TARGET EDITS [SEED]`
- Benchmark: `tools/harness/incbench.py ROUNDS TARGET1[,TARGET2...] EXE...`

Both scripts use `#!/usr/bin/env -S python3 -I`. If `env` on an older host lacks `-S`, prefix with `python3 -I` (for example, `python3 -I tools/harness/incfuzz.py ...`). `incfuzz.py` inserts its own directory onto `sys.path` to import `incbench`.

## Environment Variables

| Variable | Default | Linux Setting / Notes |
| --- | --- | --- |
| `REDEYE_WORK` | `$HOME/redeye-work` | **Set to `$HOME/redeye-work-v2`.** Holds `corpus/out/<TARGET>/{files,ref.json}` and `corpus/cp`. |
| `JAVA_HOME` | Auto-detect JDK 24, then highest JDK, then `PATH` | **Set to `$HOME/.local-jdks/jdk-24`** (or pass `env -u JAVA_HOME`). **JDK 21 default trap:** Linux environments commonly pre-export `JAVA_HOME` pointing at system JDK 21. `resolve_java_home()` returns any `JAVA_HOME` containing `bin/javac` without enforcing major 24; on startup it prints a warning to `stderr` (`warning: selected JDK major 21 (preferred 24; set JAVA_HOME to override)`). |
| `FUZZ_JAVAC` | `off` | **Used by `incfuzz.py` only.** `incfuzz.py` sets `b.ENV["REDEYE_JAVAC"] = os.environ.get("FUZZ_JAVAC", "off")`, overwriting any pre-set `REDEYE_JAVAC`. Set `FUZZ_JAVAC` instead of `REDEYE_JAVAC` to change javac fallback behavior. |
| `REDEYE_CP` | `$REDEYE_WORK/corpus/cp` | Colon-separated classpath file (`1,542` jars / `163,736` bytes on the standard Linux corpus). Override with a smaller file to reduce initial SHA-256 digesting overhead. |
| `REDEYE_ROOT` | `$REDEYE_WORK` | Working directory for worker/cold compiles and base path for relative source entries. |
| `REDEYE_AQ_JSON` | `$REDEYE_WORK/bz/aq.json` | Optional Bazel `aquery` JSON. When absent, `incbench.bazel_target()` falls through to `$REDEYE_WORK/corpus/out/<TARGET>`. |
| `TMPDIR` | `/tmp` | Scratch root for `redeye-incwork-<pid>` (copied sources, `w.jar`, `c.jar`, `@argfile`, worker stderr log). |

## Recommended Runs (`timeout` Wrappers)

Always wrap runs in `timeout -s INT --kill-after=30 <SECONDS>`. Sending `SIGINT` lets Python unwind through `finally:` so the worker closes cleanly and `$TMPDIR/redeye-incwork-<pid>` is deleted; `--kill-after=30` escalates to `SIGKILL` only if the worker hangs. (Adjust durations for your hardware and classpath size; `timeout` exits `124` on timeout and `137` if escalated to `SIGKILL`.)

| Order | Target | Files / Classes (`ref.json`) | `--release` | `EDITS` | Purpose |
| --- | --- | --- | --- | --- | --- |
| 1 | `gson` | 91 / 233 | 17 | `50` | Fast smoke run |
| 2 | `thrift` | 149 / 257 | 17 | `100` | Medium cross-file invalidation run |
| 3 | `tink-java` | 429 / 665 | 17 | `150` | Larger soak run (multi-file churn and worker RSS) |

Replace `<EXE>` with the path to the built `redeye` binary (resolved with `os.path.realpath`):

```bash
export REDEYE_WORK="$HOME/redeye-work-v2"
export JAVA_HOME="$HOME/.local-jdks/jdk-24"
export FUZZ_JAVAC=off

# 1. gson (50 edits)
timeout -s INT --kill-after=30 300 \
  tools/harness/incfuzz.py <EXE> gson 50 1

# 2. thrift (100 edits)
timeout -s INT --kill-after=30 600 \
  tools/harness/incfuzz.py <EXE> thrift 100 1

# 3. tink-java (150 edits)
timeout -s INT --kill-after=30 1200 \
  tools/harness/incfuzz.py <EXE> tink-java 150 1
```

For `incbench.py` (inherits `REDEYE_JAVAC` directly from the environment; ignores `FUZZ_JAVAC`):

```bash
timeout -s INT --kill-after=30 300 \
  tools/harness/incbench.py 5 gson,thrift <EXE1> <EXE2>
```

Redirect `stdout` to a log file and record `SEED` (default `1`) when chasing failures, since `incfuzz.py` does not stop on the first mismatch.

## Behavior on `stage/redeye-w3-plus2` (Post-`06f9b4d2`)

- **Startup JDK/path banner (`stderr`):** Both `incfuzz.py` and `incbench.py` emit `format_jdk_banner(...)` on startup showing the resolved `javac` path, version, selection source (`JAVA_HOME`, `auto-jdk24`, `auto-highest`, or `PATH`), `REDEYE_WORK`, and (for `incfuzz.py`) `FUZZ_JAVAC`. Warnings are printed for an invalid `JAVA_HOME`, non-24 JDK major, missing `REDEYE_WORK` directory, or missing explicit `REDEYE_CP` file.
- **Safely quoted `@argfile`:** `cold()` writes `@<out>.args` via `write_argfile()` / `quote_argfile_arg()`, quoting empty arguments, leading `@`, whitespace, `'`, `"`, `\`, and `#`. Combined with protobuf `WorkRequest.arguments` on `stdin` for warm runs, the `163,736`-byte classpath avoids Linux's 128 KiB `MAX_ARG_STRLEN` (`E2BIG`) limit.
- **Checked warm-up compile:** `incfuzz.py` checks `warmup_resp.exit_code != 0` before starting the fuzz timer `t0`. If warm-up fails, it prints worker output and the worker `stderr` tail to `stderr` and exits `1`.
- **Worker crash & EOF diagnostics:** `Worker.run()` catches `OSError`, `EOFError` (including closed `stdout` before a `WorkResponse`), `ValueError`, and `TypeError`, raising `RuntimeError` with the worker exit code and up to 40 lines / 8 KiB from `worker-<pid>-stderr.txt`. `incfuzz.py`'s top-level `except Exception` also dumps the `stderr` tail if not already included.
- **Clean missing-target errors:** `resolve_target_paths()` raises `FileNotFoundError` naming the missing `files` / `ref.json` paths and active `REDEYE_WORK`, `REDEYE_AQ_JSON`, and `REDEYE_CP`; `incfuzz.py` prints the error and exits non-zero.
- **Hardcoded compiler flags:** `Target.args()` always emits `--release <rel>`, `-proc:none`, `-nowarn`, `-cp <colon-joined>`, `--output <jar>`, `--verbose`, `--target_label=//x:<name>`, and all source paths (`<rel>` is `21` for `aq.json` Bazel targets and `ref.json["rel"]` for corpus targets). Annotation processing, Lombok, and warnings are not exercised.
- **No mutation of original repos:** `Target.__init__()` resolves each source via `os.path.realpath()` and copies it under `$TMPDIR/redeye-incwork-<pid>/src/<name><realpath>`, so symlinked `$REDEYE_WORK/repos` layouts are safe.
- **No-digest warm fallback (~10%):** Warm requests pass `digests=rng.random() < 0.9`, sending `inputs=[]` on roughly 10% of rounds.
- **Scratch cleanup caveat:** `finally:` closes the worker and calls `shutil.rmtree(b.W, ignore_errors=True)` on normal exit or handled errors, removing `worker-<pid>-stderr.txt` once finished. Only a hard `SIGKILL` leaves stale `redeye-incwork-*` directories under `$TMPDIR`.
- **Linux `/proc` metrics:** `Worker.cpu()` reads `/proc/<pid>/stat` and `Worker.rss()` reads `VmRSS:` from `/proc/<pid>/status` (with `ps` fallback).

## Output & Exit Codes

### Per-Failure Lines (`stdout`)

```text
VERDICT <i> <k0> warm: <vr[:200]> | cold: <vc[:200]> <compiled=N|None>
DIFF <i> <k0> <up-to-5-class-names> <r.output[:200]>
LOST ERROR <i> <k0>
```

- `<i>` is the 0-based round index; `<k0>` lists `(edit_kind, basename.java)` tuples applied in that round (1–3 edits per round, weighted `[1, 1, 1, 2, 3]`).
- A warm verdict ending in `: syntax` paired with any non-zero cold verdict increments `syntax` rather than `verdict`.
- After a non-syntax cold error, `incfuzz.py` re-runs the warm worker with `digests=True` to check for `LOST ERROR`, then reverts all edited files to `orig` with 90% probability. Whenever more than 12 files differ from `orig`, one random drifted file is reverted per round.

### Summary Lines & Exit Status

```text
<TARGET> seed <SEED> {<stat>} <secs> s, worker <rss> MB; kinds {<kinds>}
files compiled in builds that passed: median <med> mean <avg> of <total_src>
```

- Key `<stat>` counters: `ok`, `error`, `syntax`, `verdict`, `diff`, `lost`, `reached others`, `error elsewhere`.
- The second summary line is omitted if no passing round emitted `compiled=<N>`.
- Exit code: `0` when `diff`, `verdict`, and `lost` are all `0`; `1` on any mismatch or warm-up failure.
