class EvalOrder {
    static StringBuilder log = new StringBuilder();
    static int t(int n) { log.append(n).append(' '); return n; }
    static int[] arr(int n) { t(n); return new int[] {1, 2, 3, 4}; }
    static boolean b(int n, boolean r) { t(n); return r; }
    static int three(int a, int b, int c) { return a * 100 + b * 10 + c; }
    static void flush() { System.out.println(log); log.setLength(0); }
    static int boom() { t(9); throw new IllegalStateException("boom"); }
    int fld;
    static EvalOrder nul() { t(8); return null; }

    public static void main(String[] args) {
        System.out.println(t(1) + t(2) * t(3) - t(4)); flush();
        System.out.println(three(t(1), t(2), t(3))); flush();
        arr(1)[t(2)] = t(3); flush();
        System.out.println(b(1, false) && b(2, true) || b(3, true) & b(4, false) | b(5, true)); flush();
        System.out.println(b(1, true) ? t(2) : t(3)); flush();
        int i = 0; int[] a = {0, 0, 0}; a[i++] = i++; a[i] = i = 0; System.out.println(a[0] + " " + a[2] + " " + i);
        try { arr(1)[t(7)] = t(2); } catch (ArrayIndexOutOfBoundsException e) { System.out.println("aioobe"); } flush();
        try { nul().fld = t(3); } catch (NullPointerException e) { System.out.println("npe"); } flush();
        try { nul().fld += t(3); } catch (NullPointerException e) { System.out.println("npe"); } flush();
        try { arr(1)[boom()] = t(5); } catch (IllegalStateException e) { System.out.println("ise"); } flush();
        try { three(t(1), boom(), t(3)); } catch (IllegalStateException e) { System.out.println("ise"); } flush();
        int[][] m = new int[t(2)][t(3)]; System.out.println(m.length + m[0].length); flush();
        try { int[][] q = new int[t(1)][t(-1)]; } catch (NegativeArraySizeException e) { System.out.println("nase"); } flush();
        String s = "" + t(1) + b(2, true) + t(3); System.out.println(s); flush();
        int x = 5; x = x + (x = 3) * x; System.out.println(x);
        int y = 1; y += (y = 5) + y; System.out.println(y);
        int[] z = {t(1), t(2), t(3)}; flush();
        for (int q = t(0); q < t(2); q += t(1)) t(5); flush();
        new Object[] {t(1), new int[t(2)], t(3)}.clone(); flush();
    }
}
