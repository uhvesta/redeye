class CondConstNumeric {
    static final boolean ON = true;
    static final boolean OFF = false;

    static double f(int i, float f) { return ON ? i : f; }
    static double fFalse(int i, float f) { return OFF ? f : i; }
    static double fParen(int i, float f) { return (ON ? i : f); }
    static double fCast(int i, float f) { return (double) (ON ? i : f); }
    static double fNested(boolean z, int i, float f) { return ON ? (z ? i : f) : 0.0f; }
    static double fVar(boolean z, int i, float f) { return z ? i : f; }
    static double fNullEq(int i, float f) { return null == null ? i : f; }
    static double fNullNe(int i, float f) { return null != null ? f : i; }
    static double fNullEqParen(int i, float f) { return (null == null ? i : f); }
    static long mNullEqParen(boolean t) { return t ? (null == null ? 1 : 2) : 3L; }
    static double fVarParen(boolean z, int i, float f) { return (z ? i : f); }
    static double fTrueOr(boolean z, int i, float f) { return true || z ? i : f; }
    static double fFalseAnd(boolean z, int i, float f) { return false && z ? f : i; }

    public static void main(String[] args) {
        int big = 2000000007;
        System.out.println(f(big, 1.0f));
        System.out.println(fFalse(big, 1.0f));
        System.out.println(fParen(big, 1.0f));
        System.out.println(fCast(big, 1.0f));
        System.out.println(fNested(true, big, 1.0f));
        System.out.println(fNested(false, big, 1.0f));
        System.out.println(fVar(true, big, 1.0f));
        System.out.println(fVar(false, big, 1.0f));
        System.out.println(fNullEq(big, 1.0f));
        System.out.println(fNullNe(big, 1.0f));
        System.out.println(fNullEqParen(big, 1.0f));
        System.out.println(mNullEqParen(true));
        System.out.println(mNullEqParen(false));
        System.out.println(fVarParen(true, big, 1.0f));
        System.out.println(fVarParen(false, big, 1.0f));
        System.out.println(fTrueOr(true, big, 1.0f));
        System.out.println(fTrueOr(false, big, 1.0f));
        System.out.println(fFalseAnd(true, big, 1.0f));
        System.out.println(fFalseAnd(false, big, 1.0f));
    }
}
