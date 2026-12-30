class Varargs {
    static int f(Object... xs) { return xs.length; }
    static int g(int a, int... r) { return a + r.length; }

    public static void main(String[] args) {
        System.out.println(f() + f(1, "b") + g(1) * 10 + g(1, 2, 3) * 100);
    }
}
