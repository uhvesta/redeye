import java.util.*;
import java.util.concurrent.Callable;

class Bridges {
    static abstract class Node<T> { abstract T make(); void take(T t) { System.out.println("node " + t); } }
    static class StrNode extends Node<String> {
        String make() { return "made"; }
        void take(String s) { System.out.println("str " + s.length()); }
    }
    interface Copy { Object copy(); }
    static class A implements Copy, Cloneable { public A copy() { return new A(); } public String toString() { return "A"; } }
    static class B extends A { public B copy() { return new B(); } public String toString() { return "B"; } }
    static class ByLen implements Comparator<String>, Callable<Integer> {
        public int compare(String a, String b) { return a.length() - b.length(); }
        public Integer call() { return 11; }
    }
    static class Ver implements Comparable<Ver> { final int v; Ver(int v) { this.v = v; } public int compareTo(Ver o) { return Integer.compare(v, o.v); } }
    interface Shape<S extends Shape<S>> { S scale(int k); }
    static class Sq implements Shape<Sq> { int a = 2; public Sq scale(int k) { Sq s = new Sq(); s.a = a * k; return s; } }
    static <S extends Shape<S>> S big(S s) { return s.scale(10); }
    static class Base { public void hi() { System.out.println("hi"); } }
    public static class Pub extends Base { }
    interface HasGet<T> { T get(); }
    static class GetImpl { public String get() { return "inherited"; } }
    static class Both extends GetImpl implements HasGet<String> { }

    @SuppressWarnings({"unchecked", "rawtypes"})
    public static void main(String[] args) throws Exception {
        Node<String> n = new StrNode();
        n.take(n.make());
        try { ((Node) n).take(3); } catch (ClassCastException e) { System.out.println("bridge cast"); }
        Copy c = new B();
        System.out.println(c.copy());
        System.out.println(new ByLen().compare("a", "bbb") + " " + ((Callable<?>) new ByLen()).call());
        System.out.println(Collections.max(Arrays.asList(new Ver(1), new Ver(5))).v);
        System.out.println(big(new Sq()).a);
        new Pub().hi();
        HasGet<String> h = new Both();
        System.out.println(h.get());
        int bridges = 0;
        for (Class<?> k : new Class<?>[] {StrNode.class, A.class, B.class, ByLen.class, Ver.class, Sq.class, Pub.class, Both.class})
            for (java.lang.reflect.Method m : k.getDeclaredMethods()) if (m.isBridge()) bridges++;
        System.out.println(bridges);
    }
}
