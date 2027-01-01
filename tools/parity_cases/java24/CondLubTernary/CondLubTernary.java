class CondLubTernary {
    static Object boxTernary(boolean b, short s, int i) {
        return b ? s : i;
    }

    static Number boxWrapperTernary(boolean b, Short s, Integer i) {
        return b ? s : i;
    }

    static Object boxStrInt(boolean b, String s, Integer i) {
        return b ? s : i;
    }

    static Object nestedSwitchTernary(int k, boolean b, short s, int i, String str) {
        return switch (k) {
            case 0 -> b ? s : i;
            case 1 -> b ? str : (k > 0 ? i : s);
            default -> b ? (Object) str : s;
        };
    }

    static <U extends Comparable<U>> U nestedGeneric(int k, boolean b, U x, U y) {
        return switch (k) {
            case 0 -> b ? x : y;
            default -> b ? y : x;
        };
    }

    static int ternaryInSwitch(int k, boolean b, Integer a, Short s) {
        return switch (k) {
            case 1 -> b ? a : s;
            default -> (b ? s : a) + 1;
        };
    }

    public static void main(String[] args) {
        short s = 7;
        int i = 9;
        System.out.println(boxTernary(true, s, i) + ":" + boxTernary(false, s, i));
        System.out.println(boxWrapperTernary(true, s, i) + ":" + boxWrapperTernary(false, s, i));
        System.out.println(boxStrInt(true, "a", i) + ":" + boxStrInt(false, "a", i));
        System.out.println(nestedSwitchTernary(0, true, s, i, "x"));
        System.out.println(nestedSwitchTernary(0, false, s, i, "x"));
        System.out.println(nestedSwitchTernary(1, true, s, i, "x"));
        System.out.println(nestedSwitchTernary(1, false, s, i, "x"));
        System.out.println(nestedSwitchTernary(2, true, s, i, "x"));
        System.out.println(nestedSwitchTernary(2, false, s, i, "x"));
        System.out.println(nestedGeneric(0, true, "m", "n"));
        System.out.println(nestedGeneric(1, false, 11, 22));
        System.out.println(ternaryInSwitch(1, true, 5, s));
        System.out.println(ternaryInSwitch(2, false, 5, s));
    }
}
