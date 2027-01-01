class ConstMinIntLong {
    static final int MIN_I = -2147483648;
    static final long MIN_L = -9223372036854775808L;
    static final int HEX_MAX_I = 0xffffffff;
    static final int HEX_MIN_I = 0x80000000;
    static final long HEX_MAX_L = 0xffffffffffffffffL;
    static final long HEX_MIN_L = 0x8000000000000000L;

    static int tag(int x) {
        switch (x) {
            case -2147483648:
                return 1;
            case -1:
                return 2;
            default:
                return 0;
        }
    }

    public static void main(String[] args) {
        System.out.println(MIN_I + " " + HEX_MIN_I + " " + (MIN_I == Integer.MIN_VALUE));
        System.out.println(MIN_L + " " + HEX_MIN_L + " " + (MIN_L == Long.MIN_VALUE));
        System.out.println(HEX_MAX_I + " " + HEX_MAX_L + " " + tag(MIN_I) + " " + tag(HEX_MAX_I));
    }
}
