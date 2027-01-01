class SwitchPatterns {
    sealed interface S permits A, B { }
    record A(int x) implements S { }
    record B(String s) implements S { }
    enum E { P, Q }

    static int pat(S s) {
        return switch (s) {
            case A(int x) -> x;
            case B(String t) -> t.length();
        };
    }

    static int withNull(Object o) {
        return switch (o) {
            case null -> -1;
            case String s -> s.length();
            case Integer i -> i;
            default -> 0;
        };
    }

    static int guarded(Object o) {
        return switch (o) {
            case String s when s.isEmpty() -> 0;
            case String s -> s.length();
            default -> -1;
        };
    }

    static int enumPat(E e) {
        return switch (e) {
            case P -> 1;
            case Q -> 2;
            case null -> 0;
        };
    }

    static int enumMixed(E e) {
        return switch (e) {
            case P -> 10;
            case E x -> 20;
        };
    }

    public static void main(String[] args) {
        System.out.println(pat(new A(3)) + "," + pat(new B("hi")));
        System.out.println(withNull(null) + "," + withNull("abc") + "," + withNull(5));
        System.out.println(guarded("") + "," + guarded("ok"));
        System.out.println(enumPat(E.Q) + "," + enumPat(null) + "," + enumMixed(E.Q));
    }
}
