class TryResources {
    static class R implements AutoCloseable {
        final String n; final boolean bad;
        R(String n, boolean bad) { this.n = n; this.bad = bad; System.out.println("open " + n); }
        public void close() { System.out.println("close " + n); if (bad) throw new IllegalStateException("close-" + n); }
    }
    static void show(Throwable t) { System.out.print(t.getMessage()); for (Throwable s : t.getSuppressed()) System.out.print(" [" + s.getMessage() + "]"); System.out.println(); }
    static int ret() { try (R r = new R("ret", false)) { return r.n.length(); } finally { System.out.println("fin"); } }
    static void nul() { try (R r = null) { System.out.println("null ok"); } }
    static void loop() { for (int i = 0; i < 3; i++) try (R r = new R("l" + i, false)) { if (i == 0) continue; if (i == 1) break; } }

    public static void main(String[] args) {
        try (R a = new R("a", false); R b = new R("b", false)) { System.out.println("body"); }
        try (R a = new R("a", true); R b = new R("b", true)) { throw new RuntimeException("body"); } catch (RuntimeException e) { show(e); } finally { System.out.println("finally"); }
        try (R a = new R("a", true)) { System.out.println("fine"); } catch (IllegalStateException e) { show(e); }
        try (R a = new R("a", false); R b = new R(((Object) null).toString(), false)) { } catch (NullPointerException e) { System.out.println("npe"); }
        System.out.println(ret());
        nul();
        loop();
    }
}
