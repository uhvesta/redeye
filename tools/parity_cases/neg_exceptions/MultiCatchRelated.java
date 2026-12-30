class T {
    void f() {
        try { f(); } catch (IllegalArgumentException | RuntimeException e) { }
        try { f(); } catch (IllegalStateException | ArithmeticException e) { e = null; }
    }
}
