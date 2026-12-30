class TryFinally {
    static StringBuilder log = new StringBuilder();
    static int a() { try { return 1; } finally { log.append("fa "); } }
    @SuppressWarnings("finally") static int b() { try { return 1; } finally { return 2; } }
    static int c() { int x = 1; try { return x; } finally { x = 5; } }
    @SuppressWarnings("finally") static int d() { try { throw new RuntimeException(); } finally { return 3; } }
    static int e(int n) {
        try { try { if (n == 0) return 10; if (n == 1) throw new IllegalStateException("s"); if (n == 2) throw new Error("e"); log.append("body "); } catch (IllegalStateException x) { log.append("catch "); return 20; } finally { log.append("in "); } }
        finally { log.append("out "); }
        return 30;
    }
    static long wide(double d) { long l = 7; try { return l + (long) d; } finally { l = 0; d = 0; } }
    static int loop() {
        int n = 0;
        outer:
        for (int i = 0; i < 5; i++) {
            try {
                for (int j = 0; j < 5; j++) {
                    try { if (j == 1) continue; if (j == 3) continue outer; if (i == 3) break outer; n++; } finally { n += 100; }
                }
            } finally { n += 10000; }
        }
        return n;
    }
    static String nested() {
        String s = "";
        try { s += "1"; try { s += "2"; throw new Exception("x"); } finally { s += "3"; try { s += "4"; } finally { s += "5"; } } }
        catch (Exception e) { s += e.getMessage(); } finally { s += "6"; }
        return s;
    }
    static void rethrow(int k) throws java.io.IOException {
        try { if (k == 1) throw new java.io.IOException("io"); if (k == 2) throw new RuntimeException("rt"); }
        catch (final Exception e) { log.append("re "); throw e; }
    }
    static int multi(int k) {
        try { switch (k) { case 0: throw new ArithmeticException(); case 1: throw new ClassCastException(); case 2: throw new NullPointerException(); } return 0; }
        catch (ArithmeticException | ClassCastException e) { return e instanceof RuntimeException ? 1 : 2; } catch (RuntimeException e) { return 3; }
    }
    static void empty() { try { } finally { log.append("e1 "); } try { log.append("t "); } finally { } try { } catch (RuntimeException e) { } }
    static int infinite() { int i = 0; while (true) { try { if (++i > 4) return i; } finally { if (i == 2) i = 3; } } }

    public static void main(String[] args) {
        System.out.println(a() + " " + b() + " " + c() + " " + d() + " " + wide(2.5));
        for (int i = 0; i < 4; i++) try { System.out.println(e(i)); } catch (Error x) { System.out.println(x.getMessage()); }
        System.out.println(loop() + " " + nested() + " " + infinite());
        for (int i = 0; i < 3; i++) try { rethrow(i); } catch (Exception x) { System.out.println(x); }
        System.out.println(multi(0) + " " + multi(1) + " " + multi(2) + " " + multi(3));
        empty();
        System.out.println(log);
    }
}
