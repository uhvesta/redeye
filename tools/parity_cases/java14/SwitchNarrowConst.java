class SwitchNarrowConst {
    static final int X = 300;

    static byte f1(int k) {
        return (byte) switch (k) {
            case 1 -> 300;
            default -> 20;
        };
    }

    static short f2(int k) {
        return (short) switch (k) {
            case 1 -> 40000;
            default -> 0;
        };
    }

    static char f3(int k) {
        return (char) switch (k) {
            case 1 -> (byte) -1;
            default -> 0;
        };
    }

    static byte f4(int k) {
        return (byte) switch (k) {
            case 1 -> X;
            default -> 0;
        };
    }

    public static void main(String[] args) {
        System.out.println(f1(1));
        System.out.println(f1(0));
        System.out.println(f2(1));
        System.out.println(f2(0));
        System.out.println((int) f3(1));
        System.out.println((int) f3(0));
        System.out.println(f4(1));
        System.out.println(f4(0));
    }
}
