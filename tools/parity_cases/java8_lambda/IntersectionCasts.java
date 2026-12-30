import java.io.*;
import java.util.function.*;

class IntersectionCasts {
    interface Marker { default String mark() { return "marked"; } }
    interface Op { int go(int x); }

    static <T extends Comparable<T> & Serializable> T max(T a, T b) { return a.compareTo(b) > 0 ? a : b; }
    static <T extends Object & Op & Marker> String both(T t) { return t.mark() + t.go(1); }

    public static void main(String[] args) throws Exception {
        Object o = (Op & Marker) x -> x + 1;
        System.out.println(((Marker) o).mark() + ((Op) o).go(4));
        System.out.println(both((Op & Marker) x -> x * 10));
        System.out.println(max("a", "b") + max(3, 2));
        int k = 7;
        Supplier<String> s = (Supplier<String> & Serializable) () -> "ser" + k;
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        new ObjectOutputStream(bo).writeObject(s);
        System.out.println(bo.size() > 0);
        System.out.println(s instanceof Serializable);
        System.out.println(s.get());
    }
}
