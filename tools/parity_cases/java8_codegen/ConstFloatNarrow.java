class ConstFloatNarrow {
    static final int I_NAN = (int) (0.0 / 0.0);
    static final int I_POS_INF = (int) (1.0 / 0.0);
    static final int I_NEG_INF = (int) (-1.0 / 0.0);
    static final int I_BIG = (int) 1e20;
    static final int I_SMALL = (int) -1e20;

    static final int FI_NAN = (int) (0.0f / 0.0f);
    static final int FI_POS_INF = (int) (1.0f / 0.0f);
    static final int FI_NEG_INF = (int) (-1.0f / 0.0f);

    static final long L_NAN = (long) (0.0 / 0.0);
    static final long L_POS_INF = (long) (1.0 / 0.0);
    static final long L_NEG_INF = (long) (-1.0 / 0.0);
    static final long L_BIG = (long) 1e30;
    static final long L_SMALL = (long) -1e30;

    static final byte B_BIG = (byte) 1e20;
    static final short S_BIG = (short) 1e20;
    static final char C_NEG_INF = (char) (-1.0 / 0.0);
    static final char C_POS_INF = (char) (1.0 / 0.0);

    static String runtimeNarrow(double d, float f) {
        return ((int) d) + "," + ((long) d) + "," + ((int) f) + "," + ((long) f)
            + "," + ((byte) d) + "," + ((short) d) + "," + ((int) (char) d);
    }

    public static void main(String[] args) {
        System.out.println(I_NAN + " " + I_POS_INF + " " + I_NEG_INF + " " + I_BIG + " " + I_SMALL);
        System.out.println(FI_NAN + " " + FI_POS_INF + " " + FI_NEG_INF);
        System.out.println(L_NAN + " " + L_POS_INF + " " + L_NEG_INF + " " + L_BIG + " " + L_SMALL);
        System.out.println(B_BIG + " " + S_BIG + " " + ((int) C_NEG_INF) + " " + ((int) C_POS_INF));
        System.out.println(runtimeNarrow(Double.NaN, Float.NaN));
        System.out.println(runtimeNarrow(Double.POSITIVE_INFINITY, Float.POSITIVE_INFINITY));
        System.out.println(runtimeNarrow(Double.NEGATIVE_INFINITY, Float.NEGATIVE_INFINITY));
        System.out.println(runtimeNarrow(1e30, 1e20f));
        System.out.println(runtimeNarrow(-1e30, -1e20f));
    }
}
