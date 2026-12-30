class DefiniteAssignment {
    final int a; final String b; static final int C; static { int t = 3; C = t * 2; }
    DefiniteAssignment(boolean x) { if (x) { a = 1; } else { a = 2; } b = "b" + a; }
    static int f(int n) { final int r; switch (n) { case 0: r = 5; break; case 1: r = 6; break; default: throw new IllegalArgumentException(); } return r; }
    static int g(boolean p) { int x; if (p && (x = 5) > 3) return x; int y; while (true) { y = 7; break; } return y; }
    static int h(int n) { int x; try { x = Integer.parseInt("" + n); } finally { n = 0; } return x; }
    static int k() { int z; for (;;) { z = 1; if (z > 0) break; } boolean q; if (!(z == 1 && (q = true))) return 0; return q ? 8 : 9; }
    static int never() { while (true) { } }
    static int thr() { throw new UnsupportedOperationException(); }
    public static void main(String[] args) { System.out.println(new DefiniteAssignment(true).b + new DefiniteAssignment(false).b + C + f(0) + f(1) + g(true) + g(false) + h(4) + k()); int unused; int late; late = 4; System.out.println(late); }
}
