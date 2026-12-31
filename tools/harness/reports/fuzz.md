# Java Compiler Fuzzer Report

## Summary

- **Total programs run**: 1120 (Java 17: 560, Java 21: 560) across 28 rounds
- **javac acceptance rate**: 795/1120 (71.0%)
- **Compiler binaries tested**: rd-l, rd-o

### Outcome Counts

| Outcome | Count | % |
|---|---:|---:|
| WRONG CODE | 0 | 0.0% |
| REJECTS WRONGLY | 0 | 0.0% |
| ACCEPTS WRONGLY | 18 | 1.6% |
| differs, same output | 33 | 2.9% |
| identical | 648 | 57.9% |
| javac | 114 | 10.2% |
| both reject | 307 | 27.4% |

## Findings by Cause (Wrong Code First)

> No `WRONG CODE` or `REJECTS WRONGLY` cases were observed in the programs tested so far.

### [ACCEPTS WRONGLY] 01-accepts-ambig-mref: Ambiguous overloaded (inexact) method reference accepted against overloaded functional interfaces

- **Releases**: Java 17, 21
- **Reproducer**: `cases/01-accepts-ambig-mref/A.java` (8 lines)
- **Cause**: When an overloaded (inexact) method reference (`A::h` with `h(int)` and `h(String)`) is passed to an overloaded method (`f(IntUnaryOperator)` vs `f(Function<String, Integer>)`), JLS §15.12.2.1 / §15.13.1 specifies that an inexact method reference is checked only by arity/void-compatibility during applicability, making both overloads applicable and the call ambiguous. `javac` rejects it; `rd-l`/`rd-o` accepts it.

```java
import java.util.function.*;
public class A {
    static int h(int x) { return x; }
    static String h(String s) { return s; }
    static void f(IntUnaryOperator x) {}
    static void f(Function<String, Integer> x) {}
    public static void main(String[] args) { f(A::h); }
}
```

### [ACCEPTS WRONGLY] 03-accepts-dowhile-pattern: Pattern variable in `do-while` condition accepted when `javac` reports `might not have been initialized`

- **Releases**: Java 17, 21
- **Reproducer**: `cases/03-accepts-dowhile-pattern/A.java` (9 lines)
- **Cause**: When a local variable `cur` is declared unassigned before a `do { cur = ...; } while (!(cur instanceof String s));` loop, `javac` rejects `return s;` after the loop with `error: variable s might not have been initialized`, whereas `rd-o`/`rd-l` accepts it and compiles it natively (`tier=Hottest`). (Note: initializing `Object cur = null;` before the loop makes both accept identically.)

```java
public class A {
    static String f(Object[] xs) {
        int i = 0;
        Object cur;
        do { cur = xs[i++]; } while (!(cur instanceof String s));
        return s;
    }
    public static void main(String[] args) { System.out.println(f(new Object[]{"ok"})); }
}
```

### [differs, same output] 02-diff-switch-yield-finally: Extra `LineNumberTable` entries emitted for `yield` inside `try/finally` in switch expression

- **Releases**: Java 17, 21
- **Reproducer**: `cases/02-diff-switch-yield-finally/A.java` (16 lines)
- **Cause**: Bytecode (`javap -c`) is identical and runtime output matches, but `rd-l`/`rd-o` emits extra `LineNumberTable` entries on the `yield` statement when inlining the `finally` block (2 extra entries in the minimal case).

```java
public class A {
    static int f(int k) {
        return switch (k) {
            case 2 -> {
                try {
                    if (k == 2) yield 99;
                    yield 0;
                } finally {
                    System.out.println("Z");
                }
            }
            default -> -1;
        };
    }
    public static void main(String[] args) { System.out.println(f(2)); }
}
```

## Most Frequent Refusal Reasons (`javac` fallback)

| Refusal Reason | Count |
|---|---:|
| `method not certain` | 38 |
| `patterns of the same record` | 34 |
| `case label` | 19 |
| `component of a variable type` | 9 |
| `16: 'calc' is not declared here` | 4 |
| `parameter type not certain` | 4 |
| `24: 'calc' is not declared here` | 1 |
| `55: 'calc' is not declared here` | 1 |
| `63: 'calc' is not declared here` | 1 |
| `64: 'calc' is not declared here` | 1 |
| `66: 'calc' is not declared here` | 1 |
| `78: 'calc' is not declared here` | 1 |

## Round History

| Round | Rel | Exe | Profile | Seed | N | Outcomes |
|---:|---:|---|---|---:|---:|---|
| 03 | 17 | rd-l | overloads | 103 | 40 | both reject: 15, differs, same output: 10, identical: 15 |
| 04 | 21 | rd-l | modern | 104 | 40 | differs, same output: 6, identical: 17, javac: 17 |
| 05 | 17 | rd-l | v2_all | 201 | 40 | both reject: 2, differs, same output: 13, identical: 25 |
| 06 | 21 | rd-l | v2_all | 202 | 40 | both reject: 2, differs, same output: 4, identical: 24, javac: 10 |
| 07 | 17 | rd-l | all | 301 | 40 | both reject: 18, identical: 22 |
| 08 | 21 | rd-l | all | 302 | 40 | both reject: 18, identical: 22 |
| 09 | 17 | rd-o | corners_all | 401 | 40 | identical: 40 |
| 10 | 21 | rd-o | corners_all | 402 | 40 | identical: 30, javac: 10 |
| 11 | 17 | rd-o | deep_all | 501 | 40 | ACCEPTS WRONGLY: 9, both reject: 15, identical: 16 |
| 12 | 21 | rd-o | deep_all | 502 | 40 | ACCEPTS WRONGLY: 9, both reject: 16, identical: 15 |
| 13 | 17 | rd-o | ov_all | 601 | 40 | both reject: 36, identical: 4 |
| 14 | 21 | rd-o | ov_all | 602 | 40 | both reject: 37, identical: 3 |
| 15 | 17 | rd-o | new_mix | 701 | 40 | both reject: 12, identical: 19, javac: 9 |
| 16 | 21 | rd-o | overloads_all | 702 | 40 | both reject: 28, identical: 12 |
| 01 | 17 | rd-o | balanced | 101 | 40 | both reject: 3, identical: 32, javac: 5 |
| 17 | 17 | rd-o | weird_all | 801 | 40 | identical: 40 |
| 02 | 21 | rd-o | balanced | 102 | 40 | both reject: 5, identical: 31, javac: 4 |
| 18 | 21 | rd-o | weird_all | 802 | 40 | identical: 40 |
| 19 | 17 | rd-o | s_all | 901 | 40 | both reject: 28, identical: 4, javac: 8 |
| 20 | 21 | rd-o | s_all | 902 | 40 | both reject: 23, identical: 2, javac: 15 |
| 21 | 17 | rd-o | all | 1021 | 40 | both reject: 2, identical: 34, javac: 4 |
| 22 | 21 | rd-o | all | 1022 | 40 | both reject: 2, identical: 26, javac: 12 |
| 23 | 17 | rd-o | overloads_all | 1023 | 40 | both reject: 7, identical: 33 |
| 24 | 21 | rd-o | overloads_all | 1024 | 40 | both reject: 8, identical: 32 |
| 25 | 17 | rd-o | all | 1025 | 40 | both reject: 15, identical: 25 |
| 26 | 21 | rd-o | all | 1026 | 40 | both reject: 15, identical: 25 |
| 27 | 17 | rd-o | expr_numeric | 1027 | 40 | identical: 40 |
| 28 | 21 | rd-o | control_patterns | 1028 | 40 | identical: 20, javac: 20 |
