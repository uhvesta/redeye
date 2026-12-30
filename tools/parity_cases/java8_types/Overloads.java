import java.util.*;

class Overloads {
    static String f(int x) { return "int"; }
    static String f(long x) { return "long"; }
    static String f(double x) { return "double"; }
    static String f(Integer x) { return "Integer"; }
    static String f(Object x) { return "Object"; }
    static String f(int... x) { return "int..."; }
    static String g(long x) { return "long"; }
    static String g(Object x) { return "Object"; }
    static String h(Object o) { return "Object"; }
    static String h(String s) { return "String"; }
    static String h(Object... o) { return "Object..." + (o == null ? "null" : o.length); }
    static String k(char c) { return "char"; }
    static String k(int i) { return "int"; }
    static String v(String s, Object... r) { return s + r.length; }
    static String w(List<String> l) { return "List"; }
    static String w(Collection<String> l) { return "Collection"; }
    static String b(Runnable r) { return "Runnable"; }
    static String b(java.util.concurrent.Callable<?> r) { return "Callable"; }
    static String varOnly(long... x) { return "long..."; }
    static String varOnly(Integer... x) { return "Integer..."; }
    static String n(Number n) { return "Number"; }
    static String n(Comparable<?> n) { return "Comparable"; }

    public static void main(String[] args) {
        byte by = 1; short sh = 1; char ch = 'c'; long lo = 1;
        System.out.println(f(by) + f(sh) + f(ch) + f(1) + f(lo) + f(1f) + f(1.0) + f(Integer.valueOf(1)) + f(Long.valueOf(1)) + f("s") + f() + f(1, 2) + f((Object) 1));
        System.out.println(g(1) + g(Integer.valueOf(1)) + g('c') + g(1f));
        System.out.println(h("s") + h(1) + h(null, null) + h() + h((Object) null) + h((Object[]) null) + h(new String[] {"a", "b"}) + h(new int[] {1, 2}) + h((String) null));
        System.out.println(k('c') + k('c' + 1) + k((char) ('c' + 1)) + k(by));
        System.out.println(v("a") + v("a", 1) + v("a", new Object[] {1, 2, 3}) + v("a", (Object) new Object[] {1, 2, 3}) + v("a", new Integer[] {1, 2}));
        System.out.println(w(new ArrayList<>()) + w(new HashSet<>()));
        System.out.println(b(() -> { }) + b(() -> 1) + b(() -> { throw new RuntimeException(); }));
        System.out.println(n((Number) 1) + n("s"));
        StringBuilder sb = new StringBuilder();
        sb.append('a').append((int) 'a').append(1L).append(new char[] {'x', 'y'}).append((Object) "o").append(1.5f).append(true);
        System.out.println(sb);
        List<Integer> li = new ArrayList<>(Arrays.asList(5, 6, 7));
        li.remove(1);
        li.remove(Integer.valueOf(7));
        System.out.println(li);
    }
}
