class ConstShortCircuitDivZero {
    static final int A = true ? 1 : 1 / 0;
    static final int B = false ? 1 / 0 : 2;
    static final boolean C = false && (1 / 0 == 0);
    static final boolean D = true || (1 / 0 == 0);
    static final int E = true ? (byte) 3 : 1 / 0;

    static int useSwitch(int x) {
        switch (x) {
            case 1:
                return A * 10;
            case 2:
                return B * 10;
            case 3:
                return E * 10;
            default:
                return -1;
        }
    }

    public static void main(String[] args) {
        System.out.println(A + " " + B + " " + C + " " + D + " " + E);
        System.out.println(useSwitch(1) + " " + useSwitch(2) + " " + useSwitch(3) + " " + useSwitch(4));
    }
}
