class CondPatternNumeric {
    static double g(Object x, int i, float f) {
        return x instanceof Integer n ? i : f;
    }

    static double gUse(Object x, int i, float f) {
        return x instanceof Integer n ? (n != null ? i : 0) : f;
    }

    static int gStr(Object x) {
        return x instanceof String s ? s.length() : -1;
    }

    static double gInIf(Object x, int i, float f) {
        if (x != null) return x instanceof Integer n ? i : f;
        return 1;
    }

    static double gCast(Object x, int i, float f) {
        return (double) (x instanceof Integer n ? i : f);
    }

    static double gPlainInstof(Object x, int i, float f) {
        return x instanceof Integer ? i : f;
    }

    public static void main(String[] args) {
        int big = 2000000007;
        System.out.println(g(1, big, 1.0f));
        System.out.println(g("a", big, 1.0f));
        System.out.println(gUse(1, big, 1.0f));
        System.out.println(gUse("a", big, 1.0f));
        System.out.println(gStr("1234567"));
        System.out.println(gStr(0));
        System.out.println(gInIf(1, big, 1.0f));
        System.out.println(gInIf(null, big, 1.0f));
        System.out.println(gCast(1, big, 1.0f));
        System.out.println(gPlainInstof(1, big, 1.0f));
    }
}
