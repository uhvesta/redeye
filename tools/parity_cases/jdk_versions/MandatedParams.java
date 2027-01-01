class MandatedParams {
    class In {
        final int x;
        In(int x) { this.x = x; }
    }

    enum E {
        A { int v() { return 1; } },
        B { int v() { return 2; } };
        abstract int v();
    }

    public static void main(String[] args) {
        System.out.println(new MandatedParams().new In(3).x + "," + E.valueOf("A").v() + "," + E.B.v());
    }
}
