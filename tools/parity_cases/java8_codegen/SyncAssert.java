class SyncAssert {
    static final Object LOCK = new Object(); int n;
    synchronized int inc() { return ++n; }
    static synchronized String st() { return "st" + Thread.holdsLock(SyncAssert.class); }
    int block(boolean t) { synchronized (this) { if (t) return n + (Thread.holdsLock(this) ? 1000 : 0); n = 50; } synchronized (LOCK) { synchronized (this) { n++; } } return n; }
    static void thrower() { synchronized (LOCK) { throw new RuntimeException("in sync"); } }
    static int loop() { int k = 0; while (true) { synchronized (LOCK) { if (++k > 3) break; else continue; } } return k; }
    static class Inner { static void check(int x) { assert x > 0; assert x < 10 : "too big " + x; } }
    public static void main(String[] args) {
        SyncAssert s = new SyncAssert(); s.inc();
        System.out.println(s.block(true) + " " + s.block(false) + st() + loop());
        try { thrower(); } catch (RuntimeException e) { System.out.println(e.getMessage() + Thread.holdsLock(LOCK)); }
        Inner.check(5);
        try { Inner.check(-1); } catch (AssertionError e) { System.out.println("AE " + e.getMessage()); }
        try { Inner.check(11); } catch (AssertionError e) { System.out.println("AE " + e.getMessage()); }
        try { synchronized (nul()) { } } catch (NullPointerException e) { System.out.println("npe"); }
    }
    static Object nul() { return null; }
}
