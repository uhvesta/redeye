class RecPatSealedExhaust {
    sealed interface S permits A, B { }
    record A(int n) implements S { }
    record B(String tag) implements S { }
    record Wrap(S s) { }
    record Pair(S first, S second) { }

    static int evalWrap(Wrap w) {
        return switch (w) {
            case Wrap(A(int n)) -> n;
            case Wrap(B(String tag)) -> tag.length();
        };
    }

    static int evalPair(Pair p) {
        return switch (p) {
            case Pair(A(int n), A(int m)) -> n + m;
            case Pair(A(int n), B(String t)) -> n + t.length();
            case Pair(B(String t), A(int n)) -> t.length() + n;
            case Pair(B(String t1), B(String t2)) -> t1.length() + t2.length();
        };
    }

    static int evalNullSafe(Wrap w) {
        return switch (w) {
            case Wrap(A a) -> a.n();
            case Wrap(B b) -> b.tag().length();
        };
    }

    public static void main(String[] args) {
        System.out.println(evalWrap(new Wrap(new A(3))));
        System.out.println(evalWrap(new Wrap(new B("hi"))));
        System.out.println(evalPair(new Pair(new A(1), new B("abc"))));
        System.out.println(evalPair(new Pair(new B("x"), new A(4))));
        System.out.println(evalPair(new Pair(new B("ab"), new B("cd"))));
        System.out.println(evalPair(new Pair(new A(5), new A(6))));
        System.out.println(evalNullSafe(new Wrap(new A(7))));
        System.out.println(evalNullSafe(new Wrap(new B("z"))));
        try {
            System.out.println(evalWrap(new Wrap(null)));
        } catch (MatchException e) {
            System.out.println("match-ex-wrap");
        }
        try {
            System.out.println(evalPair(new Pair(new A(1), null)));
        } catch (MatchException e) {
            System.out.println("match-ex-pair");
        }
        try {
            System.out.println(evalNullSafe(new Wrap(null)));
        } catch (MatchException e) {
            System.out.println("match-ex-nullsafe");
        }
    }
}
