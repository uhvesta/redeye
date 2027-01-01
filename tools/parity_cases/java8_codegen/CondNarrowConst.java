class CondNarrowConst {
    static final int X = 300;

    static byte f1(boolean c) {
        return (byte) (c ? 300 : 20);
    }

    static short f2(boolean c) {
        return (short) (c ? 40000 : 0);
    }

    static char f3(boolean c) {
        return (char) (c ? (byte) -1 : 0);
    }

    static byte f4(boolean c) {
        return (byte) (c ? X : 0);
    }

    public static void main(String[] args) {
        System.out.println(f1(true));
        System.out.println(f1(false));
        System.out.println(f2(true));
        System.out.println(f2(false));
        System.out.println((int) f3(true));
        System.out.println((int) f3(false));
        System.out.println(f4(true));
        System.out.println(f4(false));
    }
}
