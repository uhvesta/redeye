import java.util.*;

class PatternSwitch {
    sealed interface S { } record A(int n) implements S { } record B(String s, S inner) implements S { } enum E implements S { X, Y }
    static String any(Object o) { return switch (o) { case null -> "null"; case Integer i when i > 10 -> "big" + i; case Integer i -> "int" + i; case String s when s.isEmpty() -> "empty"; case String s -> s.toUpperCase(); case int[] a -> "arr" + a.length; case Character c -> { char d = c; yield "ch" + d++; } case List<?> l when !l.isEmpty() && l.get(0) instanceof String f -> "list" + f; case Enum<?> e -> "enum" + e.name(); default -> o.getClass().getSimpleName(); }; }
    static int sealedSw(S s) { return switch (s) { case A a -> a.n(); case B(String t, A(int n)) when n > 5 -> t.length() * n; case B(var t, var in) -> 1000 + sealedSw(in); case E.X -> -1; case E.Y -> -2; }; }
    static String nullDef(String s) { return switch (s) { case "a" -> "A"; case null, default -> "nd"; }; }
    static String en(E e) { switch (e) { case X -> { return "x"; } case Y -> { return "y"; } } return "never"; }
    static void stmt(Object o) { switch (o) { case String s: System.out.print("S" + s); break; case Integer i when i == 1: System.out.print("one"); default: System.out.print("def"); } System.out.println(); }
    static <T extends S> String gen(T t) { return switch (t) { case A a -> "A"; case B b -> "B"; case E e -> "E"; }; }
    static String strGuard(String s) { return switch (s) { case "x", "y" -> "xy"; case String t when t.length() > 3 -> "long"; case "abc" -> "abc"; case String t -> "short" + t; }; }
    static String intGuard(Integer i) { return switch (i) { case 1 -> "one"; case Integer j when j < 0 -> "neg"; case 5, 6 -> "56"; case Integer j -> "" + j; }; }
    public static void main(String[] args) {
        Object[] xs = {null, 5, 50, "", "abc", new int[3], 'q', List.of("h"), List.of(), E.X, 2.5}; for (Object x : xs) System.out.print(any(x) + " "); System.out.println(); System.out.println(sealedSw(new A(3)) + " " + sealedSw(new B("ab", new A(6))) + " " + sealedSw(new B("ab", new A(1))) + " " + sealedSw(new B(null, E.Y)) + sealedSw(E.X)); System.out.println(nullDef("a") + nullDef(null) + nullDef("z") + en(E.Y) + gen(E.X) + gen(new A(1))); stmt("q"); stmt(1); stmt(2);
        for (String s : new String[] {"x", "long!", "abc", "ab"}) System.out.print(strGuard(s) + " "); for (int i : new int[] {1, -4, 6, 9}) System.out.print(intGuard(i) + " "); System.out.println(); try { stmt(null); } catch (NullPointerException e) { System.out.println("npe"); }
    }
}
