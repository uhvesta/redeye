class DoubleCompare {
    static int f(double a, double b) { if (a < b) return 1; if (a >= b) return 2; return 3; }

    public static void main(String[] args) {
        System.out.println(f(1, 2));
        System.out.println(f(2, 1));
        System.out.println(f(Double.NaN, 1));
    }
}
