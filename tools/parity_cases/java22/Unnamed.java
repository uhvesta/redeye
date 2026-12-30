import java.util.*;
import java.util.function.*;

class Unnamed {
    record P(int x, Object y) { } sealed interface S { } record A(int i) implements S { } record B(int i) implements S { } record C() implements S { }
    static String f(Object o) { return switch (o) { case P(_, String s) -> s; case P(int x, _) when x > 5 -> "big"; case P _ -> "p"; case Integer _, Long _ -> "num"; case String _ -> "str"; default -> "?"; }; }
    static int multi(S s) { return switch (s) { case A(_), B(_) -> 1; case C _ -> 2; }; }
    static int cnt = 0; static int side() { return ++cnt; }
    public static void main(String[] args) {
        System.out.println(f(new P(1, "s")) + f(new P(9, 1)) + f(new P(1, 1)) + f(3) + f(3L) + f("") + f('c')); System.out.println(multi(new A(1)) + multi(new C())); int n = 0; for (var _ : List.of(1, 2, 3)) n++; for (int i = 0, _ = side(); i < 2; i++) n++; System.out.println(n + cnt); try { Integer.parseInt("z"); } catch (NumberFormatException _) { System.out.println("nfe"); } BiFunction<Integer, Integer, Integer> g = (a, _) -> a; BinaryOperator<String> h = (_, _) -> "both"; System.out.println(g.apply(4, 5) + h.apply("", "")); int _ = side(); var _ = side(); System.out.println(cnt); try (var _ = new Scanner("")) { System.out.println("twr"); } Object o = 5; if (o instanceof Integer _) System.out.println("inst");
    }
}
