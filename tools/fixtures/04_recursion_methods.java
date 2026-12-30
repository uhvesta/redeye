class Main {
    private final int base;

    Main(int base) {
        this.base = base;
    }

    static int fib(int n) {
        if (n <= 1) return n;
        return fib(n - 1) + fib(n - 2);
    }

    int add(int x) {
        return this.base + x;
    }

    int add(int x, int y) {
        return this.base + x + y;
    }

    String add(String s) {
        return s + ":" + this.base;
    }

    public static void main(String[] args) {
        System.out.println("fib10:" + fib(10));
        Main m = new Main(7);
        System.out.println("ov1:" + m.add(5));
        System.out.println("ov2:" + m.add(5, 8));
        System.out.println("ov3:" + m.add("val"));
    }
}
