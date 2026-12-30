class FlexibleCtors {
    static class Base { final String s; Base(String s) { this.s = s; hook(); } void hook() { } }
    static class D extends Base { final int k; int m; D(int v) { if (v < 0) throw new IllegalArgumentException("neg"); int t = v * 2; k = t; String q; try { q = Integer.toString(t); } catch (RuntimeException e) { q = ""; } super(q + "!"); m = k + 1; } D() { var z = 5; this(z); } void hook() { System.out.println("k=" + k); } }
    class In { final int c; In(int c) { this.c = c + FlexibleCtors.this.o; super(); } } int o = 100;
    public static void main(String[] args) { D d = new D(4); System.out.println(d.s + d.m + new D().k); try { new D(-1); } catch (IllegalArgumentException e) { System.out.println(e.getMessage()); } System.out.println(new FlexibleCtors().new In(1).c); }
}
