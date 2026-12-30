class EffectivelyFinalTwr {
    static class R implements AutoCloseable { final String n; R(String n) { this.n = n; } public void close() { System.out.println("close " + n); } }
    final R field = new R("field");
    void f() { try (field; this.field) { System.out.println("in"); } }
    public static void main(String[] args) {
        R a = new R("a"); final R b = new R("b");
        try (a; b; R c = new R("c")) { System.out.println("body"); throw new IllegalStateException("x"); } catch (IllegalStateException e) { System.out.println(e.getMessage()); }
        new EffectivelyFinalTwr().f();
        R n = null; try (n) { System.out.println("null"); }
    }
}
