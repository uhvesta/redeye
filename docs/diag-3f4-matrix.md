# §3F.4 Diagnostic & Stream Contract Matrix

Black-box verification matrix for `REMAINING.md` §3F.4 (exit codes, stdout vs stderr routing, diagnostic limits, version/usage probes, `-Werror`, and `-implicit:*`).

Executable harness and pure-Python self-tests live in `tools/test_diag_stream_contract.py`.

## Verification Matrix

| Case ID | Category | Key Flags / Input | Expected Exit | `stdout` | `stderr` | Extra Contract Check |
|---|---|---|---:|---|---|---|
| `exit0_clean` | `exit_codes` | `-d {out} Clean.java` | `0` | empty | empty | `Clean.class` present |
| `exit1_single_error` | `exit_codes` | `-d {out} SingleError.java` | `1` | empty | non-empty | `SingleError.class` absent |
| `diag_order_multi_error` | `diag_order` | `-d {out} MultiError.java` | `1` | empty | non-empty | source order + deterministic across repeat runs |
| `xmaxerrs_cap_2` | `limits` | `-d {out} -Xmaxerrs 2 MultiError.java` | `1` | empty | non-empty | error header count `<= 2`, source order |
| `xmaxerrs_cap_1` | `limits` | `-d {out} -Xmaxerrs 1 MultiError.java` | `1` | empty | non-empty | error header count `<= 1` |
| `warn_without_werror` | `werror` | `-d {out} -Xlint:unchecked SingleWarn.java` | `0` | empty | non-empty | `SingleWarn.class` present |
| `werror_clean` | `werror` | `-d {out} -Werror -Xlint:unchecked Clean.java` | `0` | empty | empty | `Clean.class` present |
| `werror_promotes_warning` | `werror` | `-d {out} -Werror -Xlint:unchecked SingleWarn.java` | `1` | empty | non-empty | warning promoted to failure |
| `xmaxwarns_cap_1` | `limits` | `-d {out} -Xlint:unchecked -Xmaxwarns 1 MultiWarn.java` | `0` | empty | non-empty | warning header count `<= 1`, `MultiWarn.class` present |
| `xmaxwarns_cap_1_werror` | `limits` | `-d {out} -Xlint:unchecked -Xmaxwarns 1 -Werror MultiWarn.java` | `1` | empty | non-empty | warning header count `<= 1` |
| `exit2_zero_arg_usage` | `cli_usage` | *(no args)* | `2` | empty | non-empty | usage text routed to stderr |
| `exit2_no_sources` | `cli_usage` | `-d {out}` | `2` | empty | non-empty | missing source error on stderr |
| `exit2_unknown_flag` | `cli_usage` | `--no-such-redeye-test-flag` | `2` | empty | non-empty | unknown option error on stderr |
| `exit2_missing_opt_value` | `cli_usage` | `-d` | `2` | empty | non-empty | missing option argument error on stderr |
| `version_short_stderr` | `version` | `-version` | `0` | empty | non-empty | short version routed to stderr |
| `full_version_stdout` | `version` | `--full-version` | `0` | non-empty | empty | full version routed to stdout |
| `implicit_none` | `implicit` | `-d {out} -sourcepath {sp} -implicit:none Main.java` | `0` | empty | empty | `Main.class` present, `Helper.class` absent |
| `implicit_class` | `implicit` | `-d {out} -sourcepath {sp} -implicit:class Main.java` | `0` | empty | empty | `Main.class` and `Helper.class` present |

## Running

Pure unit tests (no compiler binary needed):

```sh
python3 -m unittest tools/test_diag_stream_contract.py
```

List matrix cases:

```sh
python3 tools/test_diag_stream_contract.py --list
```

Compare `build/redeye` against a reference JDK compiler (run once per target JDK 17, 21, 24, 25):

```sh
python3 tools/test_diag_stream_contract.py \
  --candidate build/redeye \
  --reference "$REF_COMPILER" \
  --release 24
```

Environment variable defaults are also supported: `REDEYE_BIN` for `--candidate` and `REF_COMPILER` for `--reference`. Use `--only <substring>` to focus on a single case ID or category (for example `--only limits` or `--only implicit`).

## Notes on Pre-Wave-2/3 Code Inspection

Observed statically in `cli/main.blood` and `cli/flags.blood` before running the matrix:

- **Zero-arg usage**: `cli/main.blood` currently prints `USAGE` to `stdout` and returns `0` (expected contract: `stderr`, exit `2`).
- **`-version`**: `cli/flags.blood` maps both `-version` and `--version` to `opts.show_version`, and `cli/main.blood` writes to `stdout` (expected contract for `-version`: `stderr`, exit `0`).
- **`--full-version`**: not yet recognized in `cli/flags.blood` (expected contract: `stdout`, exit `0`).
- **Unknown flags**: `cli/flags.blood` currently pushes unrecognized `-*` flags into `opts.extra_flags` rather than failing fast with exit `2` in `parse_flags`.
- **`-Xmaxerrs` / `-Xmaxwarns`**: recognized by `takes_value` in `cli/flags.blood` and forwarded in `extra_flags`; native enforcement is pending.
- **`-Werror` / `-implicit:none` / `-implicit:class`**: parsed in `cli/flags.blood` and forwarded to the helper path.

## Parity Rules

For every case run with both `--candidate` and `--reference`, `compare_results` checks:

1. Equal exit code (`0`, `1`, or `2`).
2. Matching stream presence on `stdout` and `stderr`.
3. Matching set of emitted `.class` files under `{out}`.
4. Matching count of `error:` or `warning:` diagnostic header lines (summary lines excluded).
5. Matching `(basename, line_number)` diagnostic order where `check_order` is set.
