class InitOrder {
    static void p(String s) { System.out.print(s + " "); }
    static int v(String s) { p(s); return s.length(); }
    static class A { static int x = v("A.x"); static { p("A.static"); } int f = v("A.f"); { p("A.init"); } A() { p("A()"); hook(); } void hook() { p("A.hook"); } }
    static class B extends A { static final int K = 5; static final Integer BOX = v("B.box"); int g = 7; final int h = 8; int i; B() { this(1); p("B()"); } B(int n) { super(); p("B(int)"); i = n; } void hook() { p("B.hook" + g + h); } }
    interface I { int Z = v("I.z"); default void d() { } } interface J { int Z = v("J.z"); }
    static class C implements I, J { static { p("C.static"); } }
    static class Lazy { static { p("Lazy"); } static final String S = "s"; static final Object O = null; }
    static int fwd() { return later; } static int before = fwd(); static int later = 9;
    static class Fail { static int x = 1 / Integer.parseInt("0"); }

    public static void main(String[] args) {
        System.out.println(B.K); new B(); System.out.println(); new B(2); System.out.println(); new C(); System.out.println();
        p(Lazy.S); System.out.println(); p("" + Lazy.O); System.out.println(before + " " + later);
        try { p("" + Fail.x); } catch (ExceptionInInitializerError e) { System.out.println(e.getCause().getMessage()); }
        try { p("" + Fail.x); } catch (NoClassDefFoundError e) { System.out.println("ncdfe"); }
        B[] none = new B[1]; System.out.println(none.length);
    }
}
