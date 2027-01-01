class SwitchGuardPatternJoin {
    record Box(Object v) { }
    record Pair(Object a, Object b) { }

    static String guarded(Object o) {
        return switch (o) {
            case Box(String s) when s.length() > 2 -> "long:" + s;
            case Box(String s) -> "short:" + s;
            case Box(Object v) when v instanceof Integer i && i > 0 -> "pos:" + i;
            case Box(Object v) -> "other:" + v;
            default -> "d";
        };
    }

    static String stmtJoined(Object o) {
        String out = "none";
        switch (o) {
            case Pair(String a, Object b):
                if (!(b instanceof Integer i)) {
                    out = a + ":nonint";
                    break;
                }
                out = a + ":" + i;
                break;
            case Pair(Integer a, Object b):
                if (!(b instanceof String s)) {
                    out = a + ":nonstr";
                    break;
                }
                out = a + ":" + s;
                break;
            default:
                out = "d";
        }
        return out;
    }

    static String guardAndBody(Object o) {
        return switch (o) {
            case Pair(String a, Object b) when b instanceof String s -> a + "+" + s;
            case Pair(String a, Object b) -> {
                if (!(b instanceof Integer i)) yield a + ":?";
                yield a + "#" + i;
            }
            case Pair(Integer a, Object b) -> a + "=" + b;
            default -> "d";
        };
    }

    public static void main(String[] args) {
        System.out.println(guarded(new Box("abcd")) + " " + guarded(new Box("a")) + " " + guarded(new Box(5)) + " " + guarded(new Box(-1)) + " " + guarded(2));
        System.out.println(stmtJoined(new Pair("x", 3)) + " " + stmtJoined(new Pair("x", true)) + " " + stmtJoined(new Pair(2, "y")) + " " + stmtJoined(new Pair(2, 9)));
        System.out.println(guardAndBody(new Pair("p", "q")) + " " + guardAndBody(new Pair("p", 7)) + " " + guardAndBody(new Pair("p", true)) + " " + guardAndBody(new Pair(4, 5)));
    }
}
