import java.util.*;

class GenericErasure {
    static class Box<T> { T v; Box(T v) { this.v = v; } T get() { return v; } void set(T t) { v = t; } }
    static class NumBox<N extends Number & Comparable<N>> extends Box<N> {
        NumBox(N n) { super(n); }
        int cmp(N o) { return v.compareTo(o); }
        double dbl() { return v.doubleValue() + get().intValue(); }
    }
    static <T> T id(T t) { return t; }
    static <T> T[] arr(T... ts) { return ts; }
    static <K extends Comparable<K>, V> V best(Map<K, V> m) {
        K k = null;
        for (Map.Entry<K, V> e : m.entrySet()) if (k == null || e.getKey().compareTo(k) > 0) k = e.getKey();
        return m.get(k);
    }

    @SuppressWarnings({"unchecked", "rawtypes"})
    public static void main(String[] args) {
        Box<String> b = new Box<>("str");
        System.out.println(b.get().length() + b.v.charAt(0));
        b.v += "x";
        System.out.println(b.v);
        Box<Integer> i = new Box<>(5);
        i.v++;
        ++i.v;
        i.v += 3;
        int n = i.v-- * 2;
        System.out.println(n + " " + i.get());
        System.out.println(new NumBox<>(4).cmp(5) + " " + new NumBox<>(2.5).dbl());
        Map<String, Integer> m = new HashMap<>();
        m.put("a", 1); m.put("z", 26);
        System.out.println(best(m) + 1);
        String[] ss = arr("p", "q");
        System.out.println(ss.length + ss[1]);
        Box raw = b;
        raw.set(42);
        try { String s = b.get(); System.out.println(s); } catch (ClassCastException e) { System.out.println("cce"); }
        Object noCast = b.get();
        System.out.println(noCast);
        System.out.println(id(id("x").length()) + 1);
        List<int[]> li = new ArrayList<>();
        li.add(new int[] {1, 2});
        System.out.println(li.get(0)[1]);
        for (int[] a : li) System.out.println(a.length);
        long widened = id(3);
        System.out.println(widened);
    }
}
