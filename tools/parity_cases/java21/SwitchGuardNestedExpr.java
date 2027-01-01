class SwitchGuardNestedExpr {
    static String classify(Object o) {
        return switch (o) {
            case String s when (switch (s.length()) {
                case 0 -> false;
                default -> true;
            }) -> "nonempty:" + s;
            case String s -> "empty";
            case null -> "null";
            default -> "other";
        };
    }

    public static void main(String[] args) {
        System.out.println(classify("hi") + " " + classify("") + " " + classify(null) + " " + classify(123));
    }
}
