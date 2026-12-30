class ConstantFolding {
    static final int A = 3 * (4 + 5) % 7 << 2 | 1;
    static final long B = 0xFFFFFFFFL + Integer.MAX_VALUE * 2;
    static final int C = 'a' * 2 >>> 1;
    static final boolean D = 3 > 2 ^ "a" == "a";
    static final String E = "x" + (A > 3 ? A : B) + (char) 97 + (byte) 257 + (int) 3.99 + (long) 1e19 + 1 / 2.0f;
    static final int F = ~A & -1 ^ 0x55;
    static final double G = 10 / 4 * 2.5 % 3;
    static final float H = (float) 0.1 + 0.2f;
    static final short S = (short) 70000;
    static final int SH = 1 << 35 >> 1;
    static final long NEG = -(-9223372036854775807L - 1);
    static final int TERN = false ? 1 / 0x7f : 4;
    static final boolean NAN = 0.0 / 0 == 0.0 / 0;
    final int inst = 5; final String is = "in" + inst;

    static int use(int x) {
        final int k = 10; final String t = "v" + k;
        switch (x) { case k: return 1; case k + 1: return 2; case A: return 3; default: return t == "v10" ? 4 : 5; }
    }
    public static void main(String[] args) {
        System.out.println(A + " " + B + " " + C + " " + D + " " + E + " " + F + " " + G + " " + H + " " + S + " " + SH + " " + NEG + " " + TERN + " " + NAN);
        System.out.println(use(10) + use(11) * 10 + use(A) * 100 + use(0) * 1000);
        ConstantFolding c = new ConstantFolding();
        System.out.println(c.is == "in5"); System.out.println(c.is == ("in" + 5).intern());
        byte b = 10; final int small = 20; byte b2 = small; char ch = 65; b2 += b; System.out.println(b2 + "" + ch);
        if (A > 100) System.out.println("never");
    }
}
