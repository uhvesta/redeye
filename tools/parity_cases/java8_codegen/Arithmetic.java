class Arithmetic {
    static int i(int x) { return x; }
    static long l(long x) { return x; }
    static float f(float x) { return x; }
    static double d(double x) { return x; }

    public static void main(String[] args) {
        System.out.println(i(Integer.MAX_VALUE) + 1);
        System.out.println(l(Long.MIN_VALUE) - 1);
        System.out.println(i(Integer.MIN_VALUE) / i(-1) + " " + i(Integer.MIN_VALUE) % i(-1));
        System.out.println(i(-7) / 2 + " " + i(-7) % 2 + " " + (i(-7) >> 1) + " " + (i(-7) >>> 28) + " " + (i(1) << 33) + " " + (l(1) << 33) + " " + (l(-1) >>> 60) + " " + (i(5) << l(2)));
        System.out.println((i(5) & 3) + " " + (i(5) | 3) + " " + (i(5) ^ 3) + " " + ~i(5) + " " + -i(5) + " " + +i(5) + " " + ~l(5));
        System.out.println((byte) i(200) + " " + (short) i(40000) + " " + (int) (char) i(-1) + " " + (int) l(1L << 32 | 7) + " " + (char) i(66));
        System.out.println((int) d(1e20) + " " + (long) d(-1e30) + " " + (int) d(Double.NaN) + " " + (int) f(3.99f) + " " + (byte) d(300.7) + " " + (char) d(65.9));
        System.out.println(d(0.0) / 0 + " " + 1 / d(0) + " " + -1 / d(0) + " " + d(-0.0) + " " + (d(0.0) == -0.0) + " " + d(5.5) % 2);
        System.out.println(f(0.1f) + f(0.2f) + " " + (d(0.1) + d(0.2)) + " " + (f(16777216f) + 1) + " " + (float) d(1e40));
        double nan = d(Double.NaN);
        System.out.println((nan < 1) + " " + (nan > 1) + " " + (nan == nan) + " " + (nan != nan) + " " + !(nan >= 1) + " " + (f(Float.NaN) <= 1));
        System.out.println((l(5) < 6) + " " + (l(5) == 5) + " " + (l(-1) > 0) + " " + (l(3) != 3));
        System.out.println(0x7fff_ffff + 0b101 + 017 + 0xFFL + 1_000 + '\u0041' + '\101');
        System.out.println(0x1.8p1 + " " + 1e-3f + " " + .5 + " " + 5.f + " " + Long.MIN_VALUE + " " + Integer.MIN_VALUE + " " + Float.MIN_VALUE + " " + Double.MAX_VALUE);
        try { System.out.println(i(1) / i(0)); } catch (ArithmeticException e) { System.out.println(e.getMessage()); }
        try { System.out.println(l(1) % l(0)); } catch (ArithmeticException e) { System.out.println(e.getMessage()); }
        System.out.println(i('a') + 'b' + " " + (char) ('a' + 1) + ('a' + 1) + " " + (short) -1 + " " + l(i(3)) * f(2) + " " + (i(3) + l(4)) + " " + 7 / 2 * 2.0);
        int[] consts = {-1, 0, 5, 6, -2, 127, 128, -128, -129, 32767, 32768, -32768, -32769, 65535};
        int s = 0;
        for (int c : consts) s = s * 31 + c;
        System.out.println(s);
        long[] lc = {0L, 1L, 2L, -1L, 1L << 40};
        System.out.println(lc[4] + lc[2]);
        float[] fc = {0f, 1f, 2f, 3f, -0f};
        System.out.println(fc[4] + " " + fc[3]);
    }
}
