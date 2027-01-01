class CondLubFrames {
    static <U extends java.io.Serializable> U sw(int k, U a, U b) {
        return switch (k) {
            case 1 -> a;
            default -> b;
        };
    }

    static <U extends Comparable<U>> U swComparable(int k, U a, U b) {
        return switch (k) {
            case 1 -> a;
            default -> b;
        };
    }

    static Object condObj(boolean z, String a, Integer b) {
        return z ? a : b;
    }

    static Object swObj(int k, String a, Integer b) {
        return switch (k) {
            case 1 -> a;
            default -> b;
        };
    }

    public static void main(String[] args) {
        System.out.println(sw(1, "a", "b") + "," + swComparable(2, 1, 2)
                + "," + condObj(true, "x", 9) + "," + swObj(0, "x", 9));
    }
}
