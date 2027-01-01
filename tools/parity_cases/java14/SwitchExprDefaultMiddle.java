class SwitchExprDefaultMiddle {
    static String colonMid(int x) {
        return switch (x) {
            case 1: yield "one";
            default: yield "def";
            case 2: yield "two";
        };
    }

    static int colonFallFromDefault(int x) {
        return switch (x) {
            default:
                System.out.print("d");
            case 2:
                yield 20;
            case 1, 3:
                yield 13;
        };
    }

    static int smallPrims(byte b, short s, char c) {
        int rb = switch (b) {
            default -> 0;
            case -128 -> 1;
            case 127 -> 2;
        };
        int rs = switch (s) {
            case Short.MIN_VALUE -> 10;
            default -> 20;
            case Short.MAX_VALUE -> 30;
        };
        boolean rc = switch (c) {
            case '\0', '\uffff' -> true;
            default -> false;
        };
        return rb + rs + (rc ? 100 : 0);
    }

    static void arrowDefaultFirst(int x) {
        switch (x) {
            default -> System.out.print("D ");
            case 0 -> System.out.print("0 ");
            case 1, 2 -> System.out.print("12 ");
        }
    }

    public static void main(String[] args) {
        for (int i = 0; i <= 3; i++) {
            System.out.print(colonMid(i) + ":" + colonFallFromDefault(i) + " ");
        }
        System.out.print(smallPrims((byte) -128, Short.MAX_VALUE, '\uffff') + " ");
        System.out.print(smallPrims((byte) 5, (short) 5, 'a') + " ");
        for (int i = 0; i <= 3; i++) {
            arrowDefaultFirst(i);
        }
        System.out.println();
    }
}
