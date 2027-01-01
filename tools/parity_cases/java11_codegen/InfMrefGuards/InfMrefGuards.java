import java.util.function.BiFunction;
import java.util.function.Function;
import java.util.function.Supplier;

public class InfMrefGuards {
    @FunctionalInterface interface VarFn<R> { R apply(String... xs); }
    static class Item {
        final String s;
        Item() { s = "c0"; }
        Item(String a) { s = "c1:" + a; }
        Item(String a, String b) { s = "c2:" + a + "," + b; }
        Item(String... xs) { s = "cv:" + String.join("-", xs); }
    }
    static String tag() { return "0"; }
    static String tag(String a) { return "1:" + a; }
    static String tag(String a, String b) { return "2:" + a + "," + b; }
    static String tag(String... xs) { return "v:" + String.join("-", xs); }
    static <R> R call(Supplier<R> f) { return f.get(); }
    static <T, R> R call(Function<T, R> f, T a) { return f.apply(a); }
    static <T, U, R> R call(BiFunction<T, U, R> f, T a, U b) { return f.apply(a, b); }
    static <R> R call(VarFn<R> f, String... xs) { return f.apply(xs); }
    public static void main(String[] args) {
        String t0 = call(InfMrefGuards::tag);
        String t1 = call(InfMrefGuards::tag, "a");
        String t2 = call(InfMrefGuards::tag, "a", "b");
        String t3 = call(InfMrefGuards::tag, "a", "b", "c");
        System.out.println(t0);
        System.out.println(t1);
        System.out.println(t2);
        System.out.println(t3);
        System.out.println(call(Item::new).s);
        System.out.println(call(Item::new, "a").s);
        System.out.println(call(Item::new, "a", "b").s);
        System.out.println(call(Item::new, "a", "b", "c").s);
    }
}
