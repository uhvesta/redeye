import java.util.*;

class InstanceofCasts {
    static class P { } static class Q extends P { private String s = "q"; } interface I { }
    static final class F implements I { }
    public static void main(String[] args) {
        Object o = new Q(); P p = (P) o; System.out.println((o instanceof P) + " " + (o instanceof Q) + (p instanceof I) + (null instanceof Object) + ((Q) p).s);
        try { I i = (I) p; } catch (ClassCastException e) { System.out.println("cce"); }
        Q n = (Q) null; System.out.println(n); String s = (String) (Object) "x"; System.out.println(s);
        List<String> l = (List<String>) (Collection<String>) new ArrayList<String>(); System.out.println(l instanceof RandomAccess); if (!(o instanceof String)) System.out.println("not"); if (o instanceof String == false) System.out.println("eq");
        int c = (int) 'a' + (int) 2.9f + (byte) (int) 300L; System.out.println(c); I x = new F(); F f = (F) x; System.out.println(f == x); System.out.println(((Object) 1) instanceof Integer ? "int" : "no");
    }
}
