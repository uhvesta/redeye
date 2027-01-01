class RecPatGenericInfer {
    record Box<T>(T value) { }
    record Pair<A, B>(A first, B second) { }

    static String readStr(Box<String> b) {
        return switch (b) {
            case Box(var s) -> s.toUpperCase();
        };
    }

    static String readNested(Box<Box<String>> b) {
        return switch (b) {
            case Box(Box(var s)) -> "nest:" + s;
        };
    }

    static String readWild(Box<? extends Number> b) {
        return switch (b) {
            case Box(Integer i) -> "int:" + i;
            case Box(Long l) -> "long:" + l;
            case Box(var n) -> n == null ? "null" : "num:" + n.doubleValue();
        };
    }

    static String readPairWild(Pair<? extends Number, ? extends CharSequence> p) {
        return switch (p) {
            case Pair(Integer i, String s) -> "is:" + i + ":" + s;
            case Pair(var n, var cs) -> "other:" + n.intValue() + ":" + cs.length();
        };
    }

    static boolean testInstanceof(Box<Box<? extends Number>> b) {
        return b instanceof Box(Box(Integer i)) && i > 0;
    }

    public static void main(String[] args) {
        System.out.println(readStr(new Box<>("ok")));
        System.out.println(readNested(new Box<>(new Box<>("hi"))));
        System.out.println(readWild(new Box<>(7)));
        System.out.println(readWild(new Box<>(9L)));
        System.out.println(readWild(new Box<>(2.5)));
        System.out.println(readWild(new Box<Number>(null)));
        System.out.println(readPairWild(new Pair<>(3, "ab")));
        System.out.println(readPairWild(new Pair<>(4.0, new StringBuilder("xyz"))));
        System.out.println(testInstanceof(new Box<Box<? extends Number>>(new Box<>(5))));
        System.out.println(testInstanceof(new Box<Box<? extends Number>>(new Box<>(-1))));
        System.out.println(testInstanceof(new Box<Box<? extends Number>>(null)));
    }
}
