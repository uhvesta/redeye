class CtorChain {
    final int a, b;
    CtorChain(int a) { this(a, 2); }
    CtorChain(int a, int b) { this.a = a; this.b = b; }

    public static void main(String[] args) {
        CtorChain t = new CtorChain(1);
        System.out.println(t.a + t.b);
    }
}
