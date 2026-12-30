import java.util.*;

class RecordPatterns {
    record P(int x, long y) { } record Line(P a, P b) { } record Box<T>(T t) { } record Pair<A, B>(A a, B b) { } record Bad(int v) { public int v() { throw new IllegalStateException("acc"); } }
    static String f(Object o) { if (o instanceof Line(P(var x1, var y1), P(int x2, long y2)) && x1 < x2) return "line" + (x1 + y1 + x2 + y2); if (o instanceof P(int x, long y)) return "p" + x + y; return "none"; }
    static int unbox(Box<Box<String>> b) { return b instanceof Box<Box<String>>(Box<String>(var s)) ? s.length() : -1; }
    static String pair(Pair<? extends Number, Object> p) { return switch (p) { case Pair<? extends Number, Object>(Integer i, String s) -> "is" + i + s; case Pair<? extends Number, Object>(var n, Pair<?, ?>(var q, var r)) -> "nest" + n + q + r; case Pair<? extends Number, Object>(Number n, Object x) -> "any" + x; }; }
    public static void main(String[] args) {
        System.out.println(f(new Line(new P(1, 2), new P(3, 4))) + f(new Line(new P(5, 2), new P(3, 4))) + f(new P(7, 8)) + f(new Line(null, null)) + f(null)); System.out.println(unbox(new Box<>(new Box<>("abc"))) + unbox(new Box<>(null))); System.out.println(pair(new Pair<>(1, "s")) + pair(new Pair<>(1.5, new Pair<>("q", 2))) + pair(new Pair<>(2L, null)));
        try { Object o = new Bad(1); if (o instanceof Bad(int v)) System.out.println(v); } catch (MatchException e) { System.out.println(e.getCause().getMessage()); } if (!(new P(1, 2) instanceof P(int q, var w))) return; System.out.println(q + w);
    }
}
