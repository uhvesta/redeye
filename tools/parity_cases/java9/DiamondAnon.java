import java.util.*;
import java.util.function.*;

class DiamondAnon {
    static abstract class Pair<A, B> { A a; B b; Pair(A a, B b) { this.a = a; this.b = b; } abstract String show(); }
    public static void main(String[] args) {
        Comparator<String> c = new Comparator<>() { @Override public int compare(String x, String y) { return y.compareTo(x); } };
        List<String> l = new ArrayList<>(List.of("a", "c", "b")); l.sort(c); System.out.println(l);
        System.out.println(new Pair<>("k", 5) { String show() { return a.length() + "" + (b + 1); } }.show());
        Supplier<Map<String, Integer>> s = () -> new HashMap<>() {{ put("in", 1); }}; System.out.println(s.get());
    }
}
