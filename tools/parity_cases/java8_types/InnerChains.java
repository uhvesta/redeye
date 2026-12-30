class InnerChains {
    String n = "outer";
    private int secret = 1;
    private static int sSecret = 2;
    private int bump(int by) { return secret += by; }

    class Mid {
        String n = "mid";
        class Deep {
            String n = "deep";
            String all() { return n + this.n + Mid.this.n + InnerChains.this.n + secret + sSecret; }
            void poke() { secret++; secret += 10; InnerChains.this.secret *= 2; sSecret--; bump(5); }
        }
        Deep deep() { return new Deep(); }
    }
    class MidChild extends Mid { MidChild() { super(); n = "midchild"; } }
    static class Elsewhere extends InnerChains.Mid {
        Elsewhere(InnerChains o) { o.super(); }
    }
    static class Nested { private int p = 4; private Nested() {} private static String hid() { return "hid"; } }

    public static void main(String[] args) {
        InnerChains o = new InnerChains();
        InnerChains.Mid.Deep d = o.new Mid().new Deep();
        System.out.println(d.all());
        d.poke();
        System.out.println(d.all());
        System.out.println(o.new MidChild().deep().all());
        System.out.println(new Elsewhere(o).new Deep().all());
        Nested x = new Nested();
        x.p += 3;
        System.out.println(x.p++ + x.p + Nested.hid());
        try {
            InnerChains none = null;
            none.new Mid();
        } catch (NullPointerException e) { System.out.println("npe"); }
    }
}
