class ManyArgs {
    static long f(int a, long b, double c, float d, String e, char g, boolean h, byte i, short j) { return (long) (a + b + c + d + e.length() + g + i + j) + (h ? 1 : 0); }

    public static void main(String[] args) {
        System.out.println(f(1, 2, 3.5, 4.5f, "five", 'c', true, (byte) 7, (short) 8));
    }
}
