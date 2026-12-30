class LongArith {
    static long f(long a, long b) { return a * b - a / b + (a % b); }

    public static void main(String[] args) {
        System.out.println(f(1L << 33, 7));
    }
}
