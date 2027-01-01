# JDK 17 / 21 / 24 / 25 Bytecode Difference Cases

Black-box `javac` + `javap -v` parity cases isolating compiler-version (`opts.javac`) bytecode differences across OpenJDK 17.0.21.1, OpenJDK 21.0.13.0.3, OpenJDK 24.0.2, and OpenJDK 25.0.5.1.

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

Note: JDK 22 was not installed in the verification environment; boundaries between 21 and 24 were not subdivided further.
