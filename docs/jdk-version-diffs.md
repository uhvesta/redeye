# JDK 17 / 21 / 24 / 25 Bytecode Differences

Summary of black-box `javac` + `javap -v` bytecode differences verified in commit `4505e85` across OpenJDK `17.0.21.1`, `21.0.13.0.3`, `24.0.2`, and `25.0.5.1`.

> Note: JDK 22 was not installed in the verification environment, so boundaries between JDK 21 and JDK 24 were not subdivided further.

## Corpus Matrix

Fixtures live under `tools/parity_cases/jdk_versions/` (see `tools/parity_cases/jdk_versions/README.md`). Unit tests exercising the `redeye.gen` version gates live in `gen/jdk_diff_tests.blood`.

| Case | Release | JDK 17 | JDK 21 | JDK 24 | JDK 25 |
|---|---|---|---|---|---|
| `ConcatDiff.java` | 17 | BSM `MethodHandle` before recipe `String`s in CP | Recipe `String`s before `MethodHandle` | Same as 21 | Same as 21 |
| `SwitchEnumOwn.java` | 17 | Synthetic `$1` with `$SwitchMap$...`; no enum `MethodParameters` | Direct `ordinal()` + `tableswitch`; unnamed `MethodParameters` | Same as 21 | Same as 21 |
| `SwitchEnumExt/` | 17 | `$1`/`$SwitchMap` emitted; no `ExtEnum` `MethodParameters` | Same `$1`/`$SwitchMap`; unnamed `ExtEnum` `MethodParameters` | Same as 21 | Same as 21 |
| `SwitchString.java` | 17 | Identical | Identical | Identical | Identical |
| `SwitchPatterns.java` | 21 | N/A | Static subject frame; `enumSwitch` with `String` labels | `Object` subject frame; `typeSwitch` with `EnumDesc` `CONSTANT_Dynamic` | Same as 24 |
| `RecordPrimPattern.java` | 21 | N/A | Direct primitive store (no `iconst_1; ifeq`) | Extra copy + `iconst_1; ifeq` per primitive component | Same as 24 |
| `RecordMethods.java` | 17 | `ObjectMethods.bootstrap` `MethodHandle` before arg CP entries | Arg CP entries before `MethodHandle` | Same as 21 | Same as 21 |
| `LambdaRef.java` | 17 | `LambdaMetafactory` MH before BSM args; class-wide lambda counter (`$0..$5`); `arrRef` takes `(I)` | BSM args before MH; class-wide counter; `arrRef` takes `(I)` | Per-method lambda counter (`$0` reset); `arrRef` takes `(Ljava/lang/Integer;)` + `intValue()` | Same as 24 |
| `MandatedParams.java` | 17 | No `MethodParameters` without `-parameters` (emitted with `-parameters`) | Unnamed `mandated`/`synthetic` `MethodParameters` without `-parameters` | Same as 21 | Same as 21 |
| `CondLubFrames.java` | 17 | No `checkcast` on bounded `U` switch arms; `(String,Integer)` frame is `Object` | `checkcast` on both arms; `(String,Integer)` frame is `Object` | Same as 21 | No `checkcast`; `(String,Integer)` frame is `Serializable` |
| `ControlFlow.java` | 17 | Exact match on `sync`/`twr`/`finally`; `assert` msg concat MH before recipe | Same bytecode; `assert` msg concat recipe before MH | Same as 21 | Same as 21 |
| `ModuleRequires/` | 17 / 11 / native | `--release 17`: `17.0.21.1`; `--release 11`: `#0`; native: `17.0.21.1` | `--release 17`: `#0`; `--release 11`: `#0`; native: `21.0.13.0.3` | `--release 17`: `17`; `--release 11`: `11`; native: `24.0.2` | `--release 17`: `17`; `--release 11`: `11`; native: `25.0.5.1` |
| `UnnamedVars.java` | 24 | N/A | N/A | Baseline | Exact match with 24 |
| `FlexCtors.java` | native | N/A | N/A | Error (preview feature disabled) | Accepted (JEP 513) |

## Version Gates in `gen/versions.blood`

All compiler-version switches are keyed off `opts.javac` (17..25) in `gen/versions.blood`:

- `own_enum_switch_map`: `opts.javac < 21` — emits synthetic `$1` / `$SwitchMap` for switches on an enum in the same top-level class on JDK 17; direct `ordinal()` + `tableswitch` on JDK 21+.
- `mandated_method_params` (added in `4505e85`): `opts.javac >= 21` — emits unnamed `mandated`/`synthetic` `MethodParameters` without `-parameters` for enum `valueOf` (`gen/class.blood`), hidden/enum/inner constructor params (`gen/gen.blood`), and anonymous enum-constant/inner constructors (`gen/local.blood`). When `-parameters` is passed, `MethodParameters` is emitted on JDK 17 as well.
- `module_base_version`: `opts.javac >= 22` — stamps `java.base`'s `requires_version` in `module-info.class` under `--release`.
- `pattern_switch_erased_subject` (enum switch interaction fixed in `4505e85`): `opts.javac >= 23` — under `--release` < 23 with `javac` 23+, pattern switches erase the synthetic subject local to `Object` and use `SwitchBootstraps.typeSwitch` with `EnumDesc` `CONSTANT_Dynamic` entries; before `javac` 23, enum pattern switches keep static subject type and `SwitchBootstraps.enumSwitch` with `String` labels (`gen/pattern.blood`).
- `prim_pattern_check`: `opts.javac >= 23` — emits an extra copy and `iconst_1; ifeq` check per primitive record pattern component.
- `cond_lub_frames`: `opts.javac >= 25` — uses sharper LUB join frames (e.g., `java/io/Serializable` instead of `java/lang/Object` for `(String, Integer)`) on conditional and switch expressions (`gen/expr.blood`).

## Differences Left Unchanged in `4505e85`

Four observed differences were intentionally left unchanged:

1. **JDK 17 `CondLubFrames` switch-arm `checkcast`**: On bounded type-parameter switch arms (`<U extends Serializable>` / `<U extends Comparable<U>>`), JDK 17 omits `checkcast`, JDK 21 and 24 emit `checkcast` on both arms, and JDK 25 omits it again alongside sharper `Serializable` join frames. `redeye` only gates `cond_lub_frames` at `opts.javac >= 25`.
2. **JDK 17 vs 21 `module-info.class` `requires_version`**: Under `--release 17`, JDK 17 stamps `17.0.21.1` (and `#0` under `--release 11`, `17.0.21.1` native), whereas JDK 21 stamps `#0` under both `--release 17` and `--release 11` (and `21.0.13.0.3` native). JDK 24/25 stamp the release number (`17`/`11`) under `--release` and their full version natively. `module_base_version` only gates `opts.javac >= 22`.
3. **JDK 21 vs 24 lambda numbering reset and `String[]::new` unboxing**: JDK 17 and 21 share a class-wide synthetic lambda counter (`$0..$5`) and emit `arrRef` taking `(I)`. JDK 24 and 25 reset the lambda counter per method (`$0`) and emit `arrRef` taking `(Ljava/lang/Integer;)` followed by `intValue()` unboxing.
4. **Bootstrap-method (`BSM`) `MethodHandle` constant-pool ordering**: JDK 17 writes the BSM `MethodHandle` before recipe `String`s / BSM arguments in `ConcatDiff`, `RecordMethods`, `LambdaRef`, and `ControlFlow` (`assert` message concatenation); JDK 21/24/25 write the recipe/argument entries before the `MethodHandle`. CP ordering is semantically equivalent for JVM verification and execution.

## `tools/parity.py` Group Handling & Merge Note

`tools/parity.py --check-corpus` expects corpus directory names to match `javaN(_topic)?` (accept from release `N`), `neg_release` (reject at some release, accept at 25), or `neg_*` (reject at latest release). Because `tools/parity_cases/jdk_versions/` contains mixed minimum releases (17, 21, 24, and native 25), `check_corpus` now includes:

```python
elif c.group == "jdk_versions": pass
```

**Merge conflict note**: Branch `fix/3f-hardening` adds `elif c.group == "extremes": pass` at the same `elif` slot in `check_corpus` in `tools/parity.py`. When merging both branches together, combine them into:

```python
elif c.group in ("extremes", "jdk_versions"):
    pass
```
