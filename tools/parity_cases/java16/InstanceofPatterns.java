import java.util.*;

class InstanceofPatterns {
    record P(Object o) { }
    static String f(Object o) { if (o instanceof String s && s.length() > 2) return "S" + s.length(); if (!(o instanceof Integer i)) return "not int"; return "I" + (i + 1); }
    static String w(Object o) { while (!(o instanceof String str)) { o = String.valueOf(o); } return str + "!"; }
    static boolean eq(Object a, Object b) { return a instanceof P p && b instanceof P q && p.o() == q.o() || a instanceof String e && e.isEmpty(); }
    String s = "field"; String shadow(Object o) { if (o instanceof String s) { return s + this.s; } return s; }
    public static void main(String[] args) {
        System.out.println(f("abcd") + f("a") + f(41) + f(null)); System.out.println(w(5)); System.out.println(eq(new P("x"), new P("x")) + " " + eq("", null) + new InstanceofPatterns().shadow("v") + new InstanceofPatterns().shadow(1)); Object o = 5; System.out.println(o instanceof Integer n ? n * 2 : -1); if (o instanceof final Integer n && n > 3) System.out.println("fin"); for (Object x = 1; x instanceof Integer k && k < 3; x = k + 1) System.out.print(k); System.out.println(); List<String> l = new ArrayList<>(List.of("z")); if (l instanceof ArrayList<String> al) System.out.println(al.get(0).length()); if (o instanceof Integer n) { n = 9; System.out.println(n); }
    }
}
