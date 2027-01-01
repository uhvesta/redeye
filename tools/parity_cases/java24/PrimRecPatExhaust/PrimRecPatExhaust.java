class PrimRecPatExhaust {
    record Prim(byte b, short s, char c, boolean z, float f) { }
    record Outer(Prim inner, int tag) { }

    static int evalPrim(Prim p) {
        return switch (p) {
            case Prim(byte b, short s, char c, boolean z, float f) ->
                    b + s + (c - 'a') + (z ? 10 : 0) + (int) f;
        };
    }

    static int evalOuter(Outer o) {
        return switch (o) {
            case Outer(Prim(byte b, short s, char c, boolean z, float f), int tag) ->
                    tag + b + s + c + (z ? 1 : 0) + (int) f;
        };
    }

    static int evalObj(Object o) {
        return switch (o) {
            case Prim(byte b, short s, char c, boolean z, float f) when z ->
                    b + s + c + (int) f;
            case Prim(byte b, short s, char c, boolean z, float f) ->
                    -(b + s + c + (int) f);
            case Outer(Prim(byte b, short s, char c, boolean z, float f), int tag) ->
                    tag * (z ? 1 : -1) + b + s + c + (int) f;
            default -> -999;
        };
    }

    static int instCheck(Object o) {
        return o instanceof Prim(byte b, short s, char c, boolean z, float f)
                ? (z ? b + s + c + (int) f : 0)
                : -1;
    }

    public static void main(String[] args) {
        Prim p1 = new Prim((byte) 1, (short) 2, 'c', true, 4.5f);
        Prim p2 = new Prim((byte) 2, (short) 3, 'a', false, 1.0f);
        Outer o1 = new Outer(p1, 10);
        System.out.println(evalPrim(p1));
        System.out.println(evalPrim(p2));
        System.out.println(evalOuter(o1));
        System.out.println(evalObj(p1));
        System.out.println(evalObj(p2));
        System.out.println(evalObj(o1));
        System.out.println(evalObj("x"));
        System.out.println(instCheck(p1));
        System.out.println(instCheck(p2));
        System.out.println(instCheck("x"));
        try {
            System.out.println(evalOuter(new Outer(null, 5)));
        } catch (MatchException e) {
            System.out.println("match-ex");
        }
    }
}
