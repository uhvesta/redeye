interface Consts {
    int A = 1;
    String S = "s" + A;
    int COMPUTED = Integer.parseInt("5");
    class Nested { static String x() { return "nested" + A; } }
    static int stat() { return A + COMPUTED; }
}

class InterfaceFields implements Consts {
    static final long L = 1L << 40;
    static final byte B = (byte) 300;
    static final char C = 'a' + 1;
    static final boolean Z = A == 1 && L > 5;
    static final float F = 1 / 3f;
    static final double D = 1e300 * 1e10;
    static final short SH = -1;
    static final String T = "t" + L + B + C + Z + F + D + SH + null;
    static final String U = "u" + 'c' + 1.0f + 1.0 + (char) 66 + (5 > 3 ? "y" : "n");
    static final Integer BOXED = 5;
    final int inst = 12;

    public static void main(String[] args) {
        System.out.println(S + COMPUTED + Nested.x() + Consts.stat());
        System.out.println(L + " " + B + " " + C + " " + Z + " " + F + " " + D + " " + SH);
        System.out.println(T);
        System.out.println(U);
        System.out.println(U == "u" + "c1.01.0By");
        System.out.println(BOXED + new InterfaceFields().inst);
        System.out.println(S == ("s1"));
    }
}
