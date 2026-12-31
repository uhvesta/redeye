class PatternSwitchJoined {
    record Box(Object v) {}
    record Pair(Object a, Object b) {}
    record Point(int x, long y) {}
    record GBox<T>(T v) {}
    sealed interface S {}
    record Wrap(Object v) implements S {}
    enum E implements S { A, B }

    static String refJoin(Object o) {
        return switch (o) {
            case Box(String s) -> "s:" + s;
            case Box(Integer i) -> "i:" + i;
            case Box(Object x) -> "o:" + x;
            default -> "d";
        };
    }

    static String nestedJoin(Object o) {
        return switch (o) {
            case Pair(String a, Box(Integer i)) -> "sbi:" + a + i;
            case Pair(String a, Box(String s)) -> "sbs:" + a + s;
            case Pair(String a, Object b) -> "so:" + a + b;
            case Pair(Integer a, Object b) -> "io:" + a + b;
            default -> "d";
        };
    }

    static String guardedJoin(Object o) {
        return switch (o) {
            case Box(String s) when s.length() > 1 -> "long:" + s;
            case Box(String s) -> "short:" + s;
            case Box(Integer i) when i > 0 -> "pos:" + i;
            case Box(Integer i) -> "nonpos:" + i;
            default -> "d";
        };
    }

    static String primJoin(Object o) {
        return switch (o) {
            case Point(int x, long y) when x > 0 -> "pos:" + (x + y);
            case Point(int x, long y) -> "other:" + (x + y);
            default -> "d";
        };
    }

    static String stmtJoin(Object o) {
        String r = "";
        switch (o) {
            case Box(String s):
                r = "S:" + s;
                break;
            case Box(Integer i):
                r = "I:" + i;
                break;
            default:
                r = "D";
        }
        return r;
    }

    static String genericJoin(GBox<? extends Number> b) {
        return switch (b) {
            case GBox<? extends Number>(Integer i) -> "int:" + i;
            case GBox<? extends Number>(Double d) -> "dbl:" + d;
            case GBox<? extends Number>(Number n) -> "num:" + n;
        };
    }

    static String sealedEnum(S s) {
        return switch (s) {
            case Wrap(String v) -> "ws:" + v;
            case Wrap(Integer v) -> "wi:" + v;
            case Wrap(Object v) -> "wo:" + v;
            case E.A -> "ea";
            case E.B -> "eb";
        };
    }

    public static void main(String[] args) {
        System.out.println(refJoin(new Box("hi")) + " " + refJoin(new Box(3)) + " " + refJoin(new Box(null)) + " " + refJoin(4));
        System.out.println(nestedJoin(new Pair("a", new Box(1))) + " " + nestedJoin(new Pair("a", new Box("b"))) + " " + nestedJoin(new Pair("a", 2)) + " " + nestedJoin(new Pair(3, 4)) + " " + nestedJoin("x"));
        System.out.println(guardedJoin(new Box("abc")) + " " + guardedJoin(new Box("a")) + " " + guardedJoin(new Box(5)) + " " + guardedJoin(new Box(-2)) + " " + guardedJoin(0));
        System.out.println(primJoin(new Point(2, 3L)) + " " + primJoin(new Point(-1, 5L)) + " " + primJoin("x"));
        System.out.println(stmtJoin(new Box("k")) + " " + stmtJoin(new Box(9)) + " " + stmtJoin("z"));
        System.out.println(genericJoin(new GBox<>(1)) + " " + genericJoin(new GBox<>(2.5)) + " " + genericJoin(new GBox<>(3L)));
        System.out.println(sealedEnum(new Wrap("x")) + " " + sealedEnum(new Wrap(7)) + " " + sealedEnum(new Wrap(null)) + " " + sealedEnum(E.A) + " " + sealedEnum(E.B));
    }
}
