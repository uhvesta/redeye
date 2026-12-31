class LineOfFoldedBranch {
    static final String S = "s";

    static String folded(boolean b) {
        return "x".concat(
            b
                ? "one"
                    + "two"
                : "three"
                    + "four"
                    + "five");
    }

    static String withConstField(boolean b) {
        return "x".concat(
            b
                ? S
                    + "two"
                : "three"
                    + S);
    }

    static int intConst(boolean b) {
        return Integer.bitCount(
            b
                ? 1
                    + 2
                : 3
                    + 4
                    + 5);
    }

    public static void main(String[] args) {
        System.out.println(folded(true));
        System.out.println(folded(false));
        System.out.println(withConstField(true));
        System.out.println(withConstField(false));
        System.out.println(intConst(true));
        System.out.println(intConst(false));
    }
}
