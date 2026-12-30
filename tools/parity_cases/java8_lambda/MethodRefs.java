import java.util.*;
import java.util.function.*;

class MethodRefs {
    final String name;
    MethodRefs(String name) { this.name = name; }
    MethodRefs() { this("default"); }
    String greet(String who) { return name + "->" + who; }
    static int sum(int... xs) { int s = 0; for (int x : xs) s += x; return s; }

    class Inner { public String toString() { return "Inner of " + name; } }
    Supplier<Inner> innerMaker() { return Inner::new; }

    static class Base { String who() { return "base"; } }
    static class Derived extends Base {
        String who() { return "derived"; }
        Supplier<String> up() { return super::who; }
    }

    public static void main(String[] args) {
        Function<String, Integer> parse = Integer::parseInt;
        System.out.println(parse.apply("42") + 1);
        Function<String, String> up = String::toUpperCase;
        System.out.println(up.apply("abc"));
        Function<String, MethodRefs> ctor = MethodRefs::new;
        Supplier<MethodRefs> ctor0 = MethodRefs::new;
        System.out.println(ctor.apply("x").name + ctor0.get().name);
        Function<String, String> bound = new MethodRefs("me")::greet;
        System.out.println(bound.apply("you"));
        BiFunction<MethodRefs, String, String> unbound = MethodRefs::greet;
        System.out.println(unbound.apply(new MethodRefs("u"), "v"));
        IntFunction<int[]> arr = int[]::new;
        System.out.println(arr.apply(3).length);
        Function<Integer, String[][]> arr2 = String[][]::new;
        System.out.println(arr2.apply(2).length);
        IntBinaryOperator va = MethodRefs::sum;
        System.out.println(va.applyAsInt(4, 5));
        System.out.println(new MethodRefs("o").innerMaker().get());
        System.out.println(new Derived().up().get());
        ToLongFunction<Integer> widen = Integer::intValue;
        System.out.println(widen.applyAsLong(7));
        int[] src = {3, 1, 2};
        Supplier<int[]> clone = src::clone;
        System.out.println(clone.get().length);
        Comparator<String> cmp = String::compareTo;
        List<String> l = new ArrayList<>(Arrays.asList("b", "a"));
        l.sort(cmp);
        System.out.println(l);
        try {
            String none = null;
            Supplier<Integer> npe = none::length;
            System.out.println("not reached");
        } catch (NullPointerException e) {
            System.out.println("npe at creation");
        }
    }
}
