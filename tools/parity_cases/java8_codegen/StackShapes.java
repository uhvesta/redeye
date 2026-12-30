import java.util.*;

class StackShapes {
    static String j(Object... o) { return Arrays.toString(o); }
    int v; StackShapes(int v) { this.v = v; } StackShapes(boolean b, String s) { this(b ? s.length() : -1); }
    static class Sub extends StackShapes { Sub(Object o) { super(o == null ? 0 : o instanceof String ? ((String) o).length() : 99); } }
    static Object pick(int i) { Object o; if (i == 0) o = "s"; else if (i == 1) o = 5; else o = new int[] {i}; return o; }
    static Number num(boolean b) { Number n = b ? (Number) 1 : 2.5; return n; }
    static long mix(int a, long b, double c, float d) { return a > 0 ? b + (c > 1 ? (long) c : a) : (long) d; }
    static CharSequence cs(boolean b) { CharSequence c; if (b) c = "str"; else c = new StringBuilder("sb"); return c; }
    static <T> T ch(boolean b, T x, T y) { return b ? x : y; }
    public static void main(String[] args) {
        boolean t = args.length == 0;
        System.out.println(j(1, t ? "a" : "b", new StackShapes(t ? 3 : 4).v, t && !t, new int[t ? 2 : 3].length));
        System.out.println(new StringBuilder(t ? "x" : "y").append(t ? 1 : 2).append(t || args[0] == null).toString());
        System.out.println(new StackShapes(true, "four").v + new Sub("abc").v + new Sub(null).v + new Sub(1).v);
        System.out.println(pick(0) + "" + pick(1) + ((int[]) pick(2))[0] + num(true) + num(false) + mix(1, 2, 3, 4) + mix(0, 2, 3, 4) + cs(true) + cs(false).length());
        List<? extends Comparable<?>> l = Arrays.asList(1, "a"); System.out.println(l);
        System.out.println(ch(t, 1, "z") + "" + ch(t, new ArrayList<String>(), new LinkedList<String>()).size());
        Object o = t ? new ArrayList<Integer>() : new HashSet<Integer>(); System.out.println(o); int x = 0; x += t ? 5 : 6; x = -(t ? x : 1); System.out.println(x);
        long a = 5; double b = 2; Object z = a > 3 ? a : b; System.out.println(z); new StackShapes(5); ((Runnable) () -> System.out.println("cast-lambda")).run();
        int i = 3; i = i++ + (i > 3 ? i-- : i++); System.out.println(i); long q = 1; q = q++ + q; System.out.println(q); long[] la = {5}; long r = la[0]++ + ++la[0]; System.out.println(r);
    }
}
