import java.util.*;
import java.util.function.*;

class NestedGenerics<T extends Comparable<? super T>> {
    class Node { T val; Node left, right; Node(T v) { val = v; } }
    private Node root;
    private int size;

    boolean add(T v) {
        if (root == null) { root = new Node(v); size++; return true; }
        Node n = root;
        while (true) {
            int c = v.compareTo(n.val);
            if (c == 0) return false;
            Node next = c < 0 ? n.left : n.right;
            if (next == null) {
                if (c < 0) n.left = new Node(v); else n.right = new Node(v);
                size++;
                return true;
            }
            n = next;
        }
    }
    void each(Consumer<? super T> f) { walk(root, f); }
    private void walk(Node n, Consumer<? super T> f) { if (n != null) { walk(n.left, f); f.accept(n.val); walk(n.right, f); } }
    static <E extends Comparable<? super E>, C extends Collection<? extends E>> List<E> sorted(C in) {
        NestedGenerics<E> t = new NestedGenerics<>();
        for (E e : in) t.add(e);
        List<E> out = new ArrayList<>();
        t.each(out::add);
        return out;
    }
    static double total(Collection<? extends Number> c) { double d = 0; for (Number n : c) d += n.doubleValue(); return d; }
    static void fill(List<? super Integer> l) { for (int i = 0; i < 3; i++) l.add(i); }

    public static void main(String[] args) {
        System.out.println(sorted(Arrays.asList(3, 1, 2, 3)));
        System.out.println(NestedGenerics.<String, List<String>>sorted(Arrays.asList("b", "a")));
        List<Number> ln = new ArrayList<>();
        fill(ln);
        System.out.println(total(ln) + ln.size());
        Map<String, Map<Integer, List<String>>> deep = new TreeMap<>();
        deep.computeIfAbsent("k", k -> new TreeMap<>()).computeIfAbsent(1, k -> new ArrayList<>()).add("v");
        System.out.println(deep.get("k").get(1).get(0).length());
        for (Map.Entry<String, Map<Integer, List<String>>> e : deep.entrySet())
            for (List<String> l : e.getValue().values()) for (String s : l) System.out.println(e.getKey() + s.toUpperCase());
    }
}
