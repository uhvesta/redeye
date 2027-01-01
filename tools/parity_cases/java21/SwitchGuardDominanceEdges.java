class SwitchGuardDominanceEdges {
    static final boolean ALWAYS_FALSE = false;

    sealed interface Expr permits Lit, Neg {
    }

    record Lit(int v) implements Expr {
    }

    record Neg(int v) implements Expr {
    }

    static String guardBeforeSubtype(Object o) {
        return switch (o) {
            case CharSequence c when ALWAYS_FALSE -> "never";
            case CharSequence c when c.length() == 0 -> "empty";
            case String s when s.charAt(0) == 'a' -> "a:" + s;
            case String s -> "str:" + s;
            case CharSequence c -> "cs:" + c.length();
            case null, default -> "other";
        };
    }

    static String sameTypeMultipleGuards(Number n) {
        return switch (n) {
            case Integer i when i == 0 -> "zero";
            case Integer i when i > 0 -> "pos:" + i;
            case Integer i -> "neg:" + i;
            case Number x when x.doubleValue() < 0 -> "negnum";
            case Number x -> "num:" + x.intValue();
        };
    }

    static String sealedGuarded(Expr e) {
        return switch (e) {
            case Expr x when x instanceof Lit l && l.v() == 0 -> "zero";
            case Lit l when l.v() < 0 -> "neglit:" + l.v();
            case Lit l -> "lit:" + l.v();
            case Neg n -> "neg:" + n.v();
        };
    }

    static String recordGuardSamePattern(Object o) {
        return switch (o) {
            case Lit(int v) when v == 1 -> "one";
            case Lit(int v) when v > 1 -> "big:" + v;
            case Lit(int v) -> "lit:" + v;
            case null -> "null";
            default -> "d";
        };
    }

    public static void main(String[] args) {
        System.out.println(
            guardBeforeSubtype("") + " "
                + guardBeforeSubtype("ab") + " "
                + guardBeforeSubtype("xy") + " "
                + guardBeforeSubtype(new StringBuilder("123")) + " "
                + guardBeforeSubtype(null) + " "
                + guardBeforeSubtype(42)
        );
        System.out.println(
            sameTypeMultipleGuards(0) + " "
                + sameTypeMultipleGuards(5) + " "
                + sameTypeMultipleGuards(-2) + " "
                + sameTypeMultipleGuards(-1.5) + " "
                + sameTypeMultipleGuards(3.5)
        );
        System.out.println(
            sealedGuarded(new Lit(0)) + " "
                + sealedGuarded(new Lit(-3)) + " "
                + sealedGuarded(new Lit(7)) + " "
                + sealedGuarded(new Neg(4))
        );
        System.out.println(
            recordGuardSamePattern(new Lit(1)) + " "
                + recordGuardSamePattern(new Lit(9)) + " "
                + recordGuardSamePattern(new Lit(0)) + " "
                + recordGuardSamePattern(null) + " "
                + recordGuardSamePattern("x")
        );
    }
}
