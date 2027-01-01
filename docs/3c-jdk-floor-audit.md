# §3C JDK Floor Audit (JDK 17 / 21 vs `jdk_version < 22u16`)

Branch base: `redeye` `fix/redeye-wave2-ultra-rec` (`281b140`).
Scope: Pure read-only audit + documentation (no `.blood` changes, nothing compiled or executed).

> **Decision**: Do **not** lower `cli/typed.blood:196` (`jdk_version < 22u16`) or `cli/ap_halfb_gate.blood:125` yet. The `< 22u16` check is an **output-parity floor**, not the JDK 23 implicit annotation-processing guard (which is already separate at `< 23u16`). Lifting JDK 17/21 safely requires closing the remaining un-gated bytecode differences in `docs/jdk-version-diffs.md`, resolving `options_said` on JDK < 22, updating the pinned refusal tests below, and running a real `tools/parity.py --cross-check` matrix once Wave 2 lands.

---

## 1. Complete Inventory of Version Checks in `cli/*.blood` and `gen/*.blood`

### 1.1 `cli/typed.blood`

| Line(s) | Symbol / Location | Check | Purpose |
|---:|---|---|---|
| `121` | `compared(release: u16)` | `release >= 8u16 && release <= 25u16` | Releases admitted for `--release`, `-source`, `-target`, and `--system` (8–16 remain conservatively gated in `redeye.gen`). |
| `196` | `typed_options_refused` | `if jdk_version < 22u16` | Refuses native compilation with `"the javac of JDK $jdk_version has not been matched yet"`. Comment cites JDK 17–20 string concatenation diffs and uncompared JDK 21. **Not** an AP-discovery guard. |
| `218–219` | `typed_options_refused` | `source > target` | Refuses `-target` older than `-source` (defaults to `opts.release ?? jdk_version`). |
| `221–225` | `typed_options_refused` | `opts.source_ver is .Some(v)` and `v < jdk_version && paths.system is .None && !nowarn && !xlint("none") && !xlint("-options")` | Refuses `-source < jdk_version` without `--release` / `--system` because `javac` emits an `[options]` warning. |
| `226–229` | `typed_options_refused` | `!compared(source)`, `release > jdk_version`, `!compared(release)` | Rejects uncompared source/release values or releases newer than the host JDK. |
| `234–237` | `processors_run` | `jdk_version < 23u16 \|\| opts.proc_full \|\| opts.processors.len() > 0 \|\| opts.processor_path.len() > 0 \|\| opts.proc_mode is .Only` | Models JDK 23 change where implicit classpath AP discovery requires an explicit option (returns `false` on `-proc:none`). |
| `258–264` | `implicit_processors_refused` | `(found.found_any \|\| found.lombok \|\| found.claims.len() > 0) && version < 23u16 && !opts.proc_full && opts.processors.len() == 0 && opts.processor_path.len() == 0` | F6 guard: on JDK < 23, refuses native compilation when any processor is discovered implicitly without `-proc:full`, `-processor`, or `-processorpath` (including zero-claim processors on JDK 21/22). |
| `350–360` | `jdk_feature_version` | Parses `JAVA_VERSION="..."`, maps `1.X` → `X`, bounds `1..=999` | Extracts host JDK feature version from `$java_home/release`. |
| `372–385` | `typed_build` | `g.opts.javac = jdk_version`, `g.level = (opts.source_ver ?? jdk_version) + 44u16`, `major = (opts.target_ver ?? jdk_version) + 44u16` | Passes host JDK feature version into `redeye.gen.Opts.javac` (used by `gen/versions.blood`). |
| `411, 610, 856, 1605, 1623` | `SourceAt.jdk_version` | Default `24u16`; overridden to `version` in `compile_typed_request` | Passed through to `read_source(...)` for JEP 400 default-encoding refusal on JDK < 18. |
| `1545–1554` | `compile_typed_request` | `jdk_feature_version` → `options_said` → `module_option_fatal` → `typed_options_refused` | Note call order: `options_said` (`cli/paths.blood`) runs **before** `typed_options_refused`, so its `jdk < 22` returns also trigger refusal. |
| `1572–1573` | `compile_typed_request` | `!compared(sys_ver)` | Refuses `--system <dir>` if the target JDK release is outside `8..=25`. |
| `1584–1590` | `compile_typed_request` | `processors_run(opts, version)` → `processing(...)` → `implicit_processors_refused(found, opts, version)` | Enforces implicit AP refusal on JDK < 23 at compile time. |

### 1.2 `cli/ap_halfb_gate.blood`

| Line(s) | Symbol | Check | Purpose |
|---:|---|---|---|
| `58–61` | `ap_halfb_processors_run` | `jdk_version < 23u16 \|\| ...` | Mirrors `processors_run` for two-phase AP eligibility. |
| `66–72` | `ap_halfb_implicit_refused` | `... && jdk_version < 23u16 && ...` | Mirrors `implicit_processors_refused` (F6 guard). |
| `125` | `can_run_ap_two_phase` | `if jdk_version < 22u16 { return .Some("JDK $jdk_version is older than 22") }` | Mirrors `typed_options_refused` floor (`22u16`). |
| `126–136` | `can_run_ap_two_phase` | `source > target`, `!compared(source)`, `release > jdk_version`, `!compared(release)`, `ap_halfb_implicit_refused` | Mirrors release/source/target and F6 checks. |

### 1.3 Other `cli/*.blood` Version Gates

| File:Line | Symbol | Check | Purpose |
|---|---|---|---|
| `cli/paths.blood:185` | `options_said` | `if target < source { ... if jdk < 22 { return .None } }` | Refuses to emit target-older-than-source diagnostic wording for JDK < 22. |
| `cli/paths.blood:192` | `options_said` | `if lint && release is .None && source < jdk && ... { if jdk < 22 { return .None } }` | Refuses to emit missing-bootstrap/system-modules warning wording for JDK < 22. |
| `cli/paths.blood:198–199` | `options_said` | `let old = lint && jdk >= 20 && source == 8; if old && jdk < 22 { return .None }` | Refuses to emit obsolete source/target 8 warning wording for JDK 20/21. |
| `cli/paths.blood:236, 250` | `paths_refused`, `paths_refused_for_typed` | `(opts.release ?? (opts.source_ver ?? 9u16)) < 9u16` | Gates module options on release >= 9. |
| `cli/charsets.blood:102` | `read_source` | `if jdk_version < 18u16 && encoding is .None` | Refuses non-ASCII (`>= 0x80`) source bytes without `-encoding` before JDK 18 (JEP 400 changed default charset to UTF-8 in JDK 18). |
| `cli/command_line.blood:161` | `level` | `v < 5u16 \|\| (raw.starts_with("1.") && v > 10u16)` | Syntax/range check for `-source` / `-target`. |
| `cli/command_line.blood:303–304` | option step | `if v > 17u16` → `.Level(...)`; `if v < 8u16` → `doubt(...)` | Defers version-upper-bound check for `> 17` to `launch.judge`. |
| `cli/command_line.blood:321` | `-proc:full` | `.Since(21u16, a.clone())` | `-proc:full` was introduced in JDK 21. |
| `cli/command_line.blood:362` | `--disable-line-doc-comments` | `.Since(23u16, a.clone())` | Markdown doc comments flag introduced in JDK 23. |
| `cli/launch.blood:195–196` | `judge` (`.Level`) | `given < 8u16 && version < 20u16 && given >= 7u16` → `.Javac`; `given > version \|\| given < 8u16` → fault | Handles JDK < 20 allowing `-source`/`-target 7`, and invalid release faults. |
| `cli/launch.blood:200` | `judge` (`.Since`) | `if version < v { fault = "invalid flag: $a" }` | Rejects flags newer than host JDK (`-proc:full` < 21, `--disable-line-doc-comments` < 23). |
| `cli/launch.blood:222, 225` | `judge` (`--release`) | `v == 7u16 && version < 20u16` → `.Javac`; `v < 8u16 \|\| v > version` → fault | Handles `--release 7` on JDK < 20 and out-of-range `--release`. |
| `cli/launch.blood:291` | `judge` | `if target >= 9u16` | `-profile` disallowed with target >= 9. |
| `cli/launch.blood:309` | `judge` | `(o.release ?? 17u16) < 9u16` | Fast-path eligibility check for pre-9 release. |
| `cli/launch.blood:399` | `settle_processing` | `let looks = version < 23u16 \|\| o.proc_given \|\| o.proc_path_given` | Turns `proc_mode` off on JDK 23+ when no AP option is given (and on JDK < 23 if no JAR on classpath/processorpath could contain processors). |
| `cli/lint.blood:491, 524` | `module_option_fatal`, `module_flags_refused` | `target < 9u16`, `(release ?? (source_ver ?? 9u16)) < 9u16` | Disallows module flags before Java 9. |
| `cli/flags.blood:153` | `classfile_major_version` | `if java_version < 5 \|\| java_version > 25` | Maps feature versions `5..=25` to major `49..=69`. |

### 1.4 `gen/versions.blood` and All Callers

All compiler-version bytecode switches in `redeye.gen` are keyed off `opts.javac` (set to `jdk_version` by `typed_build`):

| Predicate (`gen/versions.blood`) | Rule | Callers | Behavior |
|---|---|---|---|
| `own_enum_switch_map` (line `5`) | `opts.javac < 21u16` | `gen/switch.blood:95, 255` | Emits synthetic `$1` / `$SwitchMap` for switches on an enum in the same top-level class on JDK < 21; direct `ordinal()` + `tableswitch` on JDK 21+. |
| `mandated_method_params` (line `9`) | `opts.javac >= 21u16` | `gen/class.blood:484`, `gen/local.blood:333`, `gen/gen.blood:906` | Emits unnamed `mandated`/`synthetic` `MethodParameters` without `-parameters` for enum `valueOf`, hidden/enum/inner constructors, and anonymous enum-constant/inner constructors on JDK 21+. |
| `module_base_version` (line `12`) | `opts.javac >= 22u16` | `gen/module.blood:46` | Stamps `java.base`'s `requires_version` in `module-info.class` under `--release` from JDK 22+. |
| `pattern_switch_erased_subject` (line `15`) | `opts.javac >= 23u16` | `gen/pattern.blood:621, 673, 676` | Under `--release < 23` with `javac 23+`, erases pattern-switch subject local to `Object` and emits `typeSwitch` with `EnumDesc` `CONSTANT_Dynamic` entries; before `javac 23`, keeps static subject type and `enumSwitch` with `String` labels. |
| `prim_pattern_check` (line `18`) | `opts.javac >= 23u16` | `gen/pattern.blood:376` | Emits extra local copy + `iconst_1; ifeq` check for primitive record pattern components on JDK 23+. |
| `cond_lub_frames` (line `21`) | `opts.javac >= 25u16` | `gen/expr.blood:319`, `gen/switch.blood:374, 459, 462` | Uses sharper LUB join frames and omits redundant `checkcast` on conditional/switch expressions on JDK 25+. |

*(Note: `gen/` also has `g.w.major_version()` / `g.opts.level` checks in `gen/pattern.blood`, `gen/module.blood`, `gen/switch.blood`, `gen/box.blood`, `gen/lambda.blood`, `gen/local.blood`, `gen/class.blood`, `gen/expr.blood`, `gen/join.blood`, and `gen/reach.blood`. Those track target/source **release** version, not host `jdk_version`.)*

---

## 2. What `cli/typed.blood:196` (`jdk_version < 22u16`) Is Guarding

```blood
// The output is that of the javac of JDK 22 and later. Those of 17 to 20 write string concatenations differently for the
// same release, and 21 has not been compared.
if jdk_version < 22u16 { return .Some("the javac of JDK $jdk_version has not been matched yet") }
```

### 2.1 Distinction from JDK 21 vs JDK 22 vs JDK 23 AP Discovery

- **JDK 21**: Added `-proc:full` (modeled at `cli/command_line.blood:321`). Implicit classpath annotation processor discovery remained enabled by default.
- **JDK 23**: Changed default policy so annotation processors on the classpath are **not** run implicitly unless requested by an explicit option (`-proc:full`, `-proc:only`, `-processor`, `-processorpath`, `--processor-module-path`). `-proc:none` disables processing on all versions.
- **Redeye's AP guards are already at `< 23u16`**, not `< 22u16`:
  - `cli/typed.blood:236` (`processors_run`)
  - `cli/typed.blood:260` (`implicit_processors_refused`, including zero-claim processors on JDK 21/22)
  - `cli/ap_halfb_gate.blood:60` (`ap_halfb_processors_run`)
  - `cli/ap_halfb_gate.blood:68` (`ap_halfb_implicit_refused`)
  - `cli/launch.blood:399` (`settle_processing`)
- Therefore, `cli/typed.blood:196` (`< 22u16`) and `cli/ap_halfb_gate.blood:125` (`< 22u16`) are **not** guarding AP discovery; they guard **compiler-version output parity** (bytecode, constant-pool layout, and `options_said` diagnostics).

### 2.2 Why Lowering `22u16` Right Now Is Unsafe

Per black-box verification recorded in `docs/jdk-version-diffs.md` (commit `4505e85` across OpenJDK `17.0.21.1`, `21.0.13.0.3`, `24.0.2`, `25.0.5.1`), **four known bytecode differences remain un-gated**, plus **two structural gaps**:

1. **JDK 17 `CondLubFrames` switch-arm `checkcast`**: On bounded type-parameter switch arms (`<U extends Serializable>` / `<U extends Comparable<U>>`), JDK 17 omits `checkcast`, JDK 21 and 24 emit `checkcast` on both arms, and JDK 25 omits it again alongside sharper `Serializable` join frames. `redeye` only gates `cond_lub_frames` at `opts.javac >= 25u16`.
2. **JDK 17 vs 21 `module-info.class` `requires_version`**: Under `--release 17`, JDK 17 stamps `17.0.21.1` (`#0` under `--release 11`, `17.0.21.1` native); JDK 21 stamps `#0` under both `--release 17` and `--release 11` (`21.0.13.0.3` native); JDK 24/25 stamp the release number (`17`/`11`) under `--release` and full version natively. `module_base_version` only gates `opts.javac >= 22u16`.
3. **JDK 21 vs 24 lambda numbering reset and `String[]::new` unboxing**: JDK 17 and 21 use a class-wide synthetic lambda counter (`$0..$5`) and emit `arrRef` taking `(I)`. JDK 24 and 25 reset the counter per method (`$0`) and emit `arrRef` taking `(Ljava/lang/Integer;)` + `intValue()`.
4. **BSM `MethodHandle` constant-pool ordering**: JDK 17 emits the bootstrap `MethodHandle` before recipe `String`s / BSM arguments (`ConcatDiff`, `RecordMethods`, `LambdaRef`, `ControlFlow` `assert` concat); JDK 21/24/25 emit recipe/args before the `MethodHandle`. (Semantically equivalent under verification, but breaks byte-for-byte parity.)
5. **`options_said` returns `.None` on `jdk < 22`**: `cli/paths.blood:185, 192, 199` still return `.None` for JDK < 22 on target < source, `-source < jdk` options warning, and `-source 8` obsolete warning. `compile_typed_request` calls `options_said` before `typed_options_refused`, so those paths would continue to fall back even if line 196 were lowered.
6. **JDK 22 boundary unverified**: JDK 22 was not installed during `4505e85`. The cutovers `module_base_version` (`>= 22u16`), `pattern_switch_erased_subject` (`>= 23u16`), and `prim_pattern_check` (`>= 23u16`) have not been black-box checked against an actual JDK 22 binary.

*(Additionally, `cli/charsets.blood:102` correctly refuses non-ASCII bytes without `-encoding` on `jdk_version < 18u16`; that check should remain even after JDK 17 is admitted.)*

---

## 3. Existing Tests Asserting JDK 17 / 21 Refusal or Floor Boundaries

### 3.1 CLI Tests That Must Be Updated When Lowering the Floor

| File:Line(s) | Current Assertion |
|---|---|
| `cli/cli_tests.blood:320` | `typed_options_refused(must_parse(["--release", "17", "-cp", "a.jar", "-d", "out", "A.java"]), 21u16) is .Some(_)` |
| `cli/cli_tests.blood:323` | `typed_options_refused(must_parse(plain), 21u16) is .Some(_) && typed_options_refused(must_parse(plain), 22u16) is .None` |
| `cli/typed_edge_tests.blood:288–290` | `edge_refused_reason(default_opts(), 11u16 / 17u16 / 21u16) == "the javac of JDK {11,17,21} has not been matched yet"` |
| `cli/typed_edge_tests.blood:291` | `typed_options_refused(default_opts(), 22u16) is .None` (boundary check paired with `21u16`) |
| `cli/typed_edge_tests.blood:296` | `edge_refused_reason(typed_edge_parse(["--release", "17", "-cp", "a.jar", "A.java"]), 21u16) == "the javac of JDK 21 has not been matched yet"` |
| `cli/ap_halfb_gate_tests.blood:159` | `can_run_ap_two_phase(base_halfb_opts(), 21u16, ctx) is .Some(_)` |
| `cli/flags_3c3d_edge_tests.blood:377` | `c3d_said(["-source", "21", "-target", "17", "A.java"], 21u16) == "uncertain"` (tests `options_said` `jdk < 22` return) |

### 3.2 CLI Tests That Remain Valid (JDK 23 AP Boundary — Do Not Weaken)

- `cli/cli_tests.blood:328–329`: `processors_run` returns `true` for JDK 21 without `-proc:none` and `false` with `-proc:none` or on JDK 24 without AP flags.
- `cli/typed_edge_tests.blood:297–304`: `typed_options_refused` accepts JDK 22/23 with `-cp`; `implicit_processors_refused` refuses JDK 22 and accepts JDK 23.
- `cli/ap_gating_f3f5f6_tests.blood:283–317`: F6 `implicit_processors_refused` matrix across JDK `17u16`, `21u16`, `22u16` (refused) vs `23u16`, `24u16`, `25u16` (allowed).
- `cli/ap_halfb_gate_tests.blood:79, 196–197, 204–205`: F6 gate checks on JDK 22 (implicit refused, `-proc:full` allowed).

### 3.3 Existing `gen/` Version-Gate Test Coverage

- `gen/versions_tests.blood`: 6 tests covering predicate boundaries, `module-info` `requires_version`, `$SwitchMap`, `prim_pattern_check`, `pattern_switch_erased_subject`, and `cond_lub_frames`.
- `gen/jdk_diff_tests.blood`: 9 tests covering `mandated_method_params`, enum pattern switch bootstrap, concat/record/control-flow/lambda consistency, `SwitchEnumOwn` vs `Ext`, `cond_lub_frames`, and unnamed/flexible ctor gates.
- `gen/jdk_versions_edge_tests.blood`: 9 tests covering full version predicate matrix (`0, 16, 17, 20, 21, 22, 23, 24, 25, 26`), mandated params flags/names, record/anon params, enum switch matrix, sealed pattern switch subject frames, external enum pattern switch bootstrap, `cond_lub_frames`, join names, and `module-info` `requires` entries.

---

## 4. Safe Checklist to Lift JDK 17 / 21 After Wave 2 Lands

### Step 1 — Close Remaining Bytecode & CLI Differences
- [ ] Add/verify `gen/versions.blood` gates (or decide explicit byte-parity policy for CP ordering) for the 4 differences in §2.2:
  1. JDK 17 `CondLubFrames` switch-arm `checkcast` omission.
  2. JDK 17 vs 21 `module-info.class` `java.base` `requires_version` (`17.0.21.1` on JDK 17 `--release 17` vs `#0` on JDK 21 `--release 17`).
  3. JDK 17/21 vs 24/25 lambda synthetic counter reset and `String[]::new` `(I)` vs `(Ljava/lang/Integer;) + intValue()`.
  4. JDK 17 vs 21+ BSM `MethodHandle` constant-pool ordering (`ConcatDiff`, `RecordMethods`, `LambdaRef`, `ControlFlow`).
- [ ] Verify JDK 22 black-box output on `ModuleRequires`, `SwitchPatterns`, and `RecordPrimPattern` (or explicitly keep JDK 22 unverified/refused if no JDK 22 is available).
- [ ] Audit and black-box verify `options_said` (`cli/paths.blood:185, 192, 199`) message wording on JDK 17 and JDK 21 (and decide whether to lower `jdk < 22` there or keep refusing those diagnostic paths).
- [ ] Keep `cli/charsets.blood:102` (`jdk_version < 18u16 && encoding is .None`) intact; add unit tests for `read_source` on JDK 17 ASCII vs non-ASCII with/without `-encoding`.
- [ ] Keep all `< 23u16` AP discovery guards intact (`processors_run`, `implicit_processors_refused`, `ap_halfb_processors_run`, `ap_halfb_implicit_refused`, `settle_processing`).

### Step 2 — Lower Floor & Update Tests Atomically
- [ ] Lower `cli/typed.blood:196` to the verified floor (e.g. `17u16`, or `21u16` first as an incremental step) and update the stale comment at lines `194–195`.
- [ ] Mirror the exact same floor decision in `cli/ap_halfb_gate.blood:125`.
- [ ] Update the tests listed in §3.1:
  - `cli/cli_tests.blood:320, 323`
  - `cli/typed_edge_tests.blood:288–291, 296` (keep `11u16` refused!)
  - `cli/ap_halfb_gate_tests.blood:159`
  - `cli/flags_3c3d_edge_tests.blood:377` (only if `options_said` is lowered)
- [ ] Add `typed_options_refused` / `can_run_ap_two_phase` assertions confirming `16u16` (or `20u16` if lifting to 21 first) is still refused.

### Step 3 — Parity & `--cross-check` Verification Matrix
Run with real JDKs installed (`JAVA_HOME` / `~/.local-jdks/*` / `/usr/lib/jvm/*`):

| Check | Host JDK | Mode | Releases / Flags | Pass Criteria |
|---|---|---|---|---|
| `tools/parity.py --check-corpus --cross-check` | newest (24 or 25) + 17, 21, [22] | harness | all corpus cases | Document/triage every `accept/reject` or `file:line` diff between `--release N` and native `JDK N` |
| `tools/parity.py` | JDK 17 | `cli` and `worker` | `--release 8,11,17` and native (no `--release`) | 0 mismatches; verify `jdk_versions/` cases byte-for-byte against JDK 17 |
| `tools/parity.py` | JDK 21 | `cli` and `worker` | `--release 8,11,17,21` and native | 0 mismatches; verify `jdk_versions/` cases byte-for-byte against JDK 21 |
| `tools/parity.py` | JDK 22 (if installed) | `cli` and `worker` | `--release 17,21,22` and native | 0 mismatches; confirms cutovers in `gen/versions.blood` |
| `tools/parity.py` | JDK 24 & 25 | `cli` and `worker` | `--release 8,11,17,21,24[,25]` | 0 mismatches (no regressions) |
| Implicit AP negative check | JDK 17, 21, [22] | `cli` and `worker` | classpath jar with zero-claim `Processor`, no `-proc:*` | Must refuse (fallback to javac), never compile natively |
| Encoding check | JDK 17 | `cli` | non-ASCII source without `-encoding` vs with `-encoding UTF-8` | Refused without `-encoding`, accepted with `-encoding UTF-8` |
| `tools/oracle.py` | JDK 17, 21, 24, 25 | `cli` | default | 0 `COMPILE_FAIL` / `VERIFY_ERROR` / `RUNTIME_DIFF` / `CRASH` |
| 185-repo corpus (`rd.py`) | JDK 24 (and spot-check 17/21) | `cli` | `-proc:none` | 0 differ, 0 extra, 0 crashes |

---

## 5. Harness Audit (`REMAINING.md` §3F.1, §3C.1, `tools/parity.py`)

### 5.1 Fixed in This Branch (`fix/3c-jdk-floor-audit`)
1. **`tools/parity.py:536` (`check_corpus`)**: Updated `elif c.group == "jdk_versions": pass` to `elif c.group in ("extremes", "jdk_versions"): pass` (matching the merge note in `docs/jdk-version-diffs.md:56–61` for `fix/3f-hardening`).
2. **`tools/parity.py:547` (`cross_check` docstring)**: Updated stale `` `javac 24 --release N` `` to `` `javac <newest> --release N` `` to match `refs.newest` in line `549`.
3. **`REMAINING.md` §3F.1 `JAVA_VERSION="1.8..."` parsing**: Fixed major-version extraction (previously parsed `"1.8.0_402"` as `1` instead of `8`) in:
   - `tools/corpus/corpus.py` (`detect_java_home`)
   - `tools/harness/incbench.py` (`detect_java_home`)
   - `tools/corpus/gcj/common.py` (`detect_java_home`)

### 5.2 Remaining Harness Caveats (Not Changed Here)
- **`tools/parity.py` `cross_check` limitations** (`lines 546–569, 753–755`):
  - Checks accept/reject and first error `file:line` only — it does **not** compare emitted `.class` bytes against `JDK N`'s own `javac`.
  - Runs `JDK N`'s `javac` without `-encoding UTF-8`, so non-ASCII cases on JDK < 18 can depend on the host locale.
  - Prints diffs to stdout/stderr without including them in `broken`, the JSON report, or the process exit code.
- **Other `JAVA_VERSION` parsers in `tools/`**:
  - `tools/oss_junit_test.py:139` (`_jdk_major`) and `tools/flags_test.py:159` (`version_of`) still take the first numeric segment (`"1.8..."` → `1`).
  - `tools/harness/build_dropin.py:80` and `tools/harness/ap_parity.py:127` use the same `^JAVA_VERSION="(\d+)` regex.
- **Other `REMAINING.md` §3F.1 caveats** (out of scope for this branch):
  - `tools/corpus/corpus.py:149–152` `write_cp_argfile()` does not quote spaces or substitute `empty_dir` when `cp` is empty (compare `tools/corpus/gcj/common.py:90–103`).
  - `tools/corpus/gcj/run.py`, `run2.py`, `red.py`, and `case.sh` pass `cp` as a single argv element to external `gp-f` (can hit Linux 128 KiB `MAX_ARG_STRLEN`).
  - `tools/corpus/gcj/sana.py` parses macOS `sample` output only (no Linux `perf report` analyzer).
  - `REMAINING.md` §3F.7 still notes `pq.sh` and `gcj/` as needing porting, although both are already present under `tools/corpus/`.
