class PrivateNestedCtor {
    static class N { private final int v; private N(int v) { this.v = v; } private static int s() { return 2; } }

    public static void main(String[] args) {
        System.out.println(new N(3).v + N.s());
    }
}
