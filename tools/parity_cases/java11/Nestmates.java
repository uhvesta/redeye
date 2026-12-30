import java.util.function.*;

class Nestmates {
    private int p = 1; private static long sp = 2; private Nestmates() { } private Nestmates(int p) { this.p = p; } private int get() { return p; } private static String st(Object... o) { return "st" + o.length; }
    static class S { private int q = 5; private S() { } private String m() { return "S.m" + sp + new Nestmates(8).get() + st(1, 2); } private static class Deep { private static int z = 3; } }
    class In { private String r = "r"; int peek() { p += 10; p++; sp <<= 2; return p + get(); } }
    interface I { private int pi() { return 6; } static int call(I i) { return i.pi(); } }
    enum E { X { int v() { return hid(); } }; private static int hid() { return 77; } abstract int v(); }
    public static void main(String[] args) {
        S s = new S(); s.q *= 2; System.out.println(s.q + s.m() + S.Deep.z++ + S.Deep.z); Nestmates n = new Nestmates(); System.out.println(n.new In().peek() + n.new In().r + sp); System.out.println(I.call(new I() { }) + E.X.v());
        IntSupplier f = n::get; System.out.println(f.getAsInt()); Supplier<S> c = S::new; System.out.println(c.get().q); System.out.println(S.class.getNestHost().getSimpleName() + Nestmates.class.getNestMembers().length);
    }
}
