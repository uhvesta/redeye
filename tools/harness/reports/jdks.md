# `javac` Output Differences Across JDK 17–25 (Baseline: JDK 24)

## Methodology & Coverage

- **Baseline**: `javac 24.0.2` (`$HOME/.local-jdks/jdk24/jdk-24.0.2.jdk/Contents/Home`).
- **Compared JDKs**:
  - JDK 17 (`17.0.5`), JDK 18 (`18.0.2`), JDK 19 (`19.0.1`), JDK 20 (`20.0.2`), JDK 22 (`22.0.2`), JDK 23 (`23.0.2`), JDK 25 (`25.0.1`).
  - **Not checked**: **JDK 21** — `/Library/Java/JavaVirtualMachines/openjdk-21.jdk` is a broken symlink to `/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk` (file not found). Changes observed between JDK 20 and JDK 22 therefore landed in either JDK 21 or JDK 22.
- **Sources**: 694 compilation units (699 `.java` files, with the 3 `java9_module/*` subdirectories compiled as multi-file units) from:
  - `wire/tools/parity_cases` (314 `.java` files, release 8–25 by directory)
  - `neon/{infer,classes,flow,lambda,annos}` (300 `.java` files, `--release 17`)
  - `neon/{patterns,large}` (85 `.java` files, `--release 21`)
- **Options**: `--release min(N, needed) -proc:none -nowarn`, invoked via `javax.tools.ToolProvider.getSystemJavaCompiler()` (`BatchCompile.java`), and compared byte-for-byte on all emitted `.class` files.
- **Not compared**: The 6 `parity_cases/java25` files cannot be compiled with `--release 25` on JDK 24. Units that fail to compile on either JDK N or JDK 24 (negative tests, or Java 21 features under `--release 17..20`) are excluded from the byte comparison.

### Summary Counts

| JDK N vs 24 | Both Compiled | Byte-Identical | Differing Units | N Failed | 24 Failed |
|---:|---:|---:|---:|---:|---:|
| **17** | 489 | 113 | 376 | 205 | 204 |
| **18** | 489 | 114 | 375 | 205 | 204 |
| **19** | 489 | 114 | 375 | 205 | 204 |
| **20** | 490 | 114 | 376 | 204 | 204 |
| **22** | 573 | 436 | 137 | 121 | 120 |
| **23** | 574 | 486 | 88 | 120 | 120 |
| **25** | 573 | 532 | 41 | 115 | 115 |

---

## Causes (Most Frequent First)

### 1. `BootstrapMethods` Constant Pool Order (`bsm_cp_order`)
- **Versions**: `javac 17–20` emit the bootstrap `MethodHandle` before its static arguments; `javac 22–25` emit the static arguments before the bootstrap `MethodHandle`.
- **Reproducer** (`--release 17`):
```java
class BsmOrder {
    static String f(int x) {
        return "a=" + x;
    }
}
```
- **Exact difference**: Immediately after the `Utf8 "BootstrapMethods"` constant pool entry:
  - `javac 17–20`: `#N = MethodHandle` (`StringConcatFactory.makeConcatWithConstants` / `LambdaMetafactory.metafactory`), followed by its `Methodref`/`Class`/`NameAndType`/`Utf8`, followed by the static bootstrap argument entries (e.g. `String "a=\u0001"`).
  - `javac 22–25`: static bootstrap argument entries first, followed by the bootstrap `MethodHandle` and its referenced entries.
- **Rule**: Applies to every class emitting a `BootstrapMethods` attribute (string concatenation `invokedynamic`, lambdas/method references, pattern switches). Verified on `BsmOrder.java`, `SwitchExprYield.java`, and `Boxing.java`.

---

### 2. Nested Lambda Synthetic Method Numbering (`lambda_numbering`)
- **Versions**: `javac 17–23` vs `javac 24–25`.
- **Reproducer** (`--release 17`):
```java
import java.util.function.Supplier;
class NestedLam {
    static Supplier<Supplier<String>> f() {
        return () -> () -> "hi";
    }
}
```
- **Exact difference**:
  - `javac 17–23`: inner lambda is numbered *before* outer lambda (post-order: outer is `lambda$f$1`, inner is `lambda$f$0`; in `Basics.java`, `lambda$main$8`, `lambda$main$7`, `lambda$main$6`, `lambda$main$5`).
  - `javac 24–25`: outer lambda is numbered *before* inner lambda (pre-order: outer is `lambda$f$0`, inner is `lambda$f$1`; in `Basics.java`, `lambda$main$5`, `lambda$main$6`, `lambda$main$7`, `lambda$main$8`).
- **Rule**: Whenever a lambda expression contains another lambda expression in the same enclosing method, `javac 24–25` assigns synthetic `lambda$<method>$<N>` indices in outer-to-inner order instead of inner-to-outer order. Also affects `MethodRefs.java` where array-constructor method references (`String[][]::new` targeting `Function<Integer, String[][]>`) changed their synthetic lambda parameter descriptor from `(I)[[Ljava/lang/String;` (JDK 23) to `(Ljava/lang/Integer;)[[Ljava/lang/String;` (JDK 24+).

---

### 3. Eager `String.valueOf(Object)` Before `StringConcatFactory` (`indy_concat_valueof`)
- **Versions**: `javac 17–18` vs `javac 19–25`.
- **Reproducer** (`--release 17`):
```java
class ConcatObj {
    static String f(Object o) {
        return "x=" + o;
    }
}
```
- **Exact difference**:
  - `javac 17–18`: passes `o` directly to `invokedynamic makeConcatWithConstants:(Ljava/lang/Object;)Ljava/lang/String;`.
  - `javac 19–25`: emits `invokestatic java/lang/String.valueOf:(Ljava/lang/Object;)Ljava/lang/String;` before the `invokedynamic`, and changes the `invokedynamic` descriptor to `(Ljava/lang/String;)Ljava/lang/String;`.
- **Rule**: For any `+` string concatenation compiled via `invokedynamic` (`--release 9+`) with a non-`String` reference operand, `javac 19+` eagerly converts the operand via `String.valueOf(Object)` so `toString()` side effects occur in left-to-right evaluation order before the bootstrap call. Primitives and `String` operands are unaffected.

---

### 4. Default `MethodParameters` Attribute on Synthetic/Mandated Parameters (`method_parameters_default`)
- **Versions**: `javac 17–20` omit `MethodParameters` unless `-parameters` is passed; `javac 22–25` emit `MethodParameters` by default for methods/constructors with synthetic or mandated parameters.
- **Reproducer** (`--release 17`):
```java
class InnerParam {
    class In {
        int x;
    }
}
```
- **Exact difference**: On `InnerParam$In.<init>(InnerParam)`:
  - `javac 17–20`: no `MethodParameters` attribute.
  - `javac 22–25`: emits `MethodParameters` with `<no name>  final mandated` (and `<no name>  synthetic` on bridge methods such as `Comparable.compareTo(Object)` and enum constructors).
- **Rule**: Even without `-parameters`, `javac 22–25` emits `MethodParameters` whenever a method or constructor has any `ACC_SYNTHETIC` or `ACC_MANDATED` parameter (inner-class enclosing `this$0`, enum `$enum$name`/`$enum$ordinal`, bridge methods, local/anonymous captured variables).

---

### 5. Pattern-Matching `switch` Selector Local Type & Codegen (`pattern_switch_codegen_22`)
- **Versions**: `javac 22` vs `javac 23–25` (only applies to `--release 21+` pattern switches).
- **Reproducer** (`--release 21`):
```java
class PatSw {
    sealed interface S {}
    record A(int x) implements S {}
    record B(String s) implements S {}
    static int f(S s) {
        return switch (s) {
            case A(int x) -> x;
            case B(String t) -> t.length();
        };
    }
}
```
- **Exact difference**: In `StackMapTable` for the pattern-switch loop/dispatch frames:
  - `javac 22`: the synthetic local holding the switch selector has the static selector type (e.g. `locals = [ class PatSw$S, int ]`, or `class Patterns02$Boxed`).
  - `javac 23–25`: the synthetic local is typed as `class java/lang/Object` (e.g. `locals = [ class java/lang/Object, int ]`), accompanied by minor stack/locals/line-number differences in `typeSwitch` / `MatchException` lowering.
- **Rule**: Applies to pattern-matching `switch` statements/expressions compiled with `SwitchBootstraps.typeSwitch`.

---

### 6. Synthetic `access$N` vs `lambda$...` Method Ordering (`synthetic_access_order`)
- **Versions**: `javac 17–23` vs `javac 24–25`.
- **Reproducer** (`--release 17`):
```java
class AccessLam {
    private int x = 1;
    class In {
        Runnable r() { return () -> System.out.println(x); }
    }
}
```
- **Exact difference**: In classes that contain both synthetic `access$N` accessor methods (e.g. for `--release 8` or `protected` super-accessors as in `Classes38.java`) and synthetic `lambda$...` methods:
  - `javac 17–23`: emits `lambda$...` before `access$000` in the method table and constant pool.
  - `javac 24–25`: emits `access$000` before `lambda$...`.
- **Rule**: Under `--release 11+`, nestmates avoid `access$N` for private members, so this triggers in `--release 8` or when `protected` super-class members require synthetic `access$N` methods alongside lambdas in the same class.

---

### 7. Conditional / Switch Expression `StackMapTable` Merge Type (`smt_merge_type_25`)
- **Versions**: `javac 17–24` vs `javac 25`.
- **Reproducer** (`--release 17`):
```java
class TernaryFrame {
    static Object f(boolean b) {
        return b ? Integer.valueOf(1) : "a";
    }
}
```
- **Exact difference**: At the merge point of `?:` (and `switch` expression arms):
  - `javac 17–24`: `StackMapTable` records `stack = [ class java/lang/Object ]` (the target/erased type).
  - `javac 25`: `StackMapTable` records `stack = [ class java/io/Serializable ]` (the more specific LUB of `Integer` and `String`). Similarly, in `YieldType.java` (`Collection<String>` switch returning `ArrayList` on both arms), `javac 25` records `stack = [ class java/util/ArrayList ]` instead of `java/util/Collection` and omits a redundant `checkcast java/util/Collection`; in `Annos55.java` (`T` vs `null`), `javac 25` records `class Annos55$ConstOnly` instead of `java/lang/Object`.
- **Rule**: `javac 25` computes a sharper frame type at conditional/switch-expression join points, independent of `--release` (observed with `--release 8`, `14`, `17`, and `21`).

---

### 8. Enum `switch` Synthetic `$1` (`$SwitchMap$...`) Class (`enum_switch_map_class`)
- **Versions**: `javac 17–20` vs `javac 22–25`.
- **Reproducer** (`--release 17`):
```java
class EnumSw {
    enum E { A, B }
    static int f(E e) {
        switch (e) {
            case A: return 1;
            default: return 2;
        }
    }
}
```
- **Exact difference**:
  - `javac 17–20`: emits a separate synthetic anonymous class `EnumSw$1.class` holding the `$SwitchMap$...` array.
  - `javac 22–25`: does not emit `EnumSw$1.class` (inlines or avoids the synthetic `$1` holder class).
- **Rule**: Observed on all 7 enum-switch units in `--release 8..17` (`SwitchEnum.java`, `SwitchExpr.java`, `SwitchExprEnum.java`, etc.).

---

### 9. Local/Anonymous Class Captured Variable & Outer `this$0` Forwarding (`local_anon_capture_24`)
- **Versions**: `javac 17–23` vs `javac 24–25`.
- **Reproducer** (`--release 17`):
```java
class LocalCap {
    static Object f(String cap) {
        return new Object() {
            Object g() {
                return new Object() {
                    public String toString() { return cap; }
                };
            }
        };
    }
}
```
- **Exact difference**:
  - `javac 17–23`: `LocalCap$1$1.<init>` takes only `(LocalCap$1)` and accesses `cap` via `this$0.val$cap`.
  - `javac 24–25`: `LocalCap$1$1.<init>` takes `(LocalCap$1, String)` and stores its own `val$cap` field directly. Conversely, in `Annos59.java` (nested inner class constructor creating an anonymous class), `javac 24–25` drops a redundant outer `this$0` parameter (`(Inner)` instead of `(Inner, Mid)`).
- **Rule**: `javac 24–25` changed synthetic constructor capture forwarding for nested local/anonymous classes.

---

### 10. `SwitchBootstraps.typeSwitch` Primitive Component Label (`type_switch_prim_condy`)
- **Versions**: `javac 23–24` emit `ConstantBootstraps.primitiveClass`; `javac 22` and `javac 25` emit boxed wrapper `Class` (`java/lang/Integer`).
- **Reproducer** (`--release 21`):
```java
class PrimPat {
    record R(int x) {}
    record W(R r, boolean b) {}
    static int f(W w) {
        return switch (w) {
            case W(R(int x), boolean b) when b -> x;
            case W(R(int x), boolean b) -> -x;
        };
    }
}
```
- **Exact difference**: In the `BootstrapMethods` arguments for `SwitchBootstraps.typeSwitch`:
  - `javac 23–24`: passes a `CONSTANT_Dynamic` (`ConstantBootstraps.primitiveClass` for `I:Ljava/lang/Class;`).
  - `javac 22` and `javac 25`: passes `CONSTANT_Class java/lang/Integer` (no `ConstantBootstraps.primitiveClass` entry).
- **Rule**: Triggered by nested record pattern switches with guarded primitive components under `--release 21+`.

---

### 11. `module-info.class` `java.base` `requires_version` (`module_info_version`)
- **Versions**: `javac 17–20` vs `javac 22–25`.
- **Reproducer** (`--release 9`):
```java
module m.test {
}
```
- **Exact difference**:
  - `javac 17–20`: `Module` attribute records `requires mandated java.base;` with no version string.
  - `javac 22–25`: `Module` attribute records `requires mandated java.base;` with version `"9"` (`Utf8 "9"` in constant pool).
- **Rule**: With `--release N`, `javac 22–25` stamps the target release number as `java.base`'s `requires_version` in `module-info.class`.

---

### 12. Extra `LineNumberTable` Entry on Multi-line Increment / Compound Assignment (`lnt_inc_compound`)
- **Versions**: `javac 17–20` vs `javac 22–25` (observed in `PrePostInc.java`, `CompoundAssign.java`, `InnerChains.java`, `DiamondAnon.java`).
- **Reproducer** (`--release 8`, from `PrePostInc.java`):
  - `javac 22–25` emits an additional `LineNumberTable` entry (e.g. `line 3: 9`) that `javac 17–20` omits.

---

## Causes vs. `javac` Versions (Units Hit)

Note: A single compilation unit can hit multiple causes (e.g., a file with both a lambda and a string concatenation hits both `bsm_cp_order` and `indy_concat_valueof`). Counts are number of compilation units differing from `javac 24.0.2`.

| Cause | 17 | 18 | 19 | 20 | 22 | 23 | 25 | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `bsm_cp_order` | 353 | 353 | 353 | 354 | 0 | 0 | 0 | 1413 |
| `lambda_numbering` | 163 | 163 | 163 | 164 | 82 | 79 | 13* | 827 |
| `indy_concat_valueof` | 244 | 244 | 5* | 5* | 29* | 2* | 0 | 529 |
| `method_parameters_default` | 129 | 129 | 129 | 130 | 1 | 1 | 0 | 519 |
| `pattern_switch_codegen_22` | 0 | 0 | 0 | 0 | 66 | 0 | 0 | 66 |
| `synthetic_access_order` | 10 | 10 | 10 | 10 | 7 | 7 | 0 | 54 |
| `smt_merge_type_25` | 0 | 0 | 0 | 0 | 0 | 0 | 34 | 34 |
| `enum_switch_map_class` | 7 | 7 | 7 | 7 | 0 | 0 | 0 | 28 |
| `lnt_inc_compound` / other LNT | 7 | 6 | 6 | 6 | 1 | 1 | 1 | 28 |
| `local_anon_capture_24` / other code+flags | 3 | 2 | 2 | 2 | 13 | 15 | 0 | 37 |
| `type_switch_prim_condy` | 0 | 0 | 0 | 0 | 8 | 0 | 9 | 17 |
| `module_info_version` / other attr | 3 | 3 | 3 | 3 | 1 | 0 | 0 | 13 |

\* Small residual counts in `lambda_numbering` (JDK 25) and `indy_concat_valueof` (JDK 19–23) are secondary constant-pool/bytecode index shifts in classes that also contain lambdas or `String.valueOf` calls alongside another primary diff (e.g. `smt_merge_type_25` or `pattern_switch_codegen_22`).

### Implications for a Compiler Targeting `javac 24` and `javac 25` Only
Between `javac 24` and `javac 25`, **532 / 573 (92.8%)** compiled units are already byte-for-byte identical. The **41** units that differ are driven by just **two** causes:
1. **`smt_merge_type_25`** (34 units): sharper `StackMapTable` merge types at conditional/switch-expression join points (and occasional redundant `checkcast` elimination).
2. **`type_switch_prim_condy`** (9 units): `javac 24` emits `ConstantBootstraps.primitiveClass` for primitive record-pattern switch labels, whereas `javac 25` emits boxed `java/lang/Integer`.
