class Booleans {
    static int n;
    static boolean c(boolean b) { n++; return b; }
    static final boolean DEBUG = false;
    static boolean cmp(int a, int b, Object o) { return a < b && o != null || !(a == b) && o == null; }

    public static void main(String[] args) {
        boolean a = c(true), b = c(false);
        System.out.println(a && !b || b);
        System.out.println(!(a && b) + " " + !(a || b) + " " + (a ^ b) + " " + (a == b) + " " + (a != b));
        if (!(a && (b || a))) System.out.println("x"); else System.out.println("y");
        if (DEBUG) { System.out.println("dead"); }
        if (DEBUG && a) System.out.println("dead2");
        if (!DEBUG || c(true)) System.out.println("live");
        boolean r = a && c(false) || c(true) && !c(false);
        System.out.println(r + " " + n);
        System.out.println(cmp(1, 2, "") + " " + cmp(2, 2, null) + " " + cmp(3, 2, null));
        int i = 0;
        do { i++; if (i == 3) continue; if (i > 5) break; } while (i < 10 && !(i == 8));
        System.out.println(i);
        for (;;) { if (i-- < 0) break; }
        System.out.println(i);
        while (true) { if (++i > 3) break; }
        System.out.println(i);
        Boolean box = a; if (box) System.out.println("unboxed"); if (!box || box && a) System.out.println("again");
        Object o = null; System.out.println(o == null ? "null" : "set"); if (o != null) System.out.println("set");
        boolean z; if ((z = c(true)) && z) System.out.println(z);
        boolean x = i > 2 == a; System.out.println(x);
        int k = a ? b ? 1 : 2 : 3; System.out.println(k);
        long l = 5; double d = 1.5; System.out.println((l > 4 && d < 2) + " " + (l >= 6 || d >= 1.5));
    }
}
