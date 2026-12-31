class PatternSwitchOrder {
    static String totalBeforeNull(Object o) {
        return switch (o) {
            case Object x -> "obj:" + x;
            case null -> "null";
        };
    }

    static int patternInNonPatternCase(Object o, Object y) {
        return switch (o) {
            case String s -> s.length();
            case null -> y instanceof Integer n ? n : 0;
            default -> y instanceof Integer n ? n + 1 : -1;
        };
    }

    public static void main(String[] args) {
        System.out.println(totalBeforeNull("a") + " " + totalBeforeNull(null));
        System.out.println(patternInNonPatternCase("ab", 1) + " " + patternInNonPatternCase(null, 5) + " " + patternInNonPatternCase(3, 7));
    }
}
