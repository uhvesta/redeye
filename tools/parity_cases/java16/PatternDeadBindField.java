class PatternDeadBindField {
    String s = "init";
    String sink = "";

    void inElse(Object o) {
        if (o instanceof String s) {
            sink = s;
        } else {
            s = "else";
        }
    }

    void inNegatedIf(Object o) {
        if (!(o instanceof String s)) {
            s = "neg";
        } else {
            sink = s;
        }
    }

    void inAndOr(Object o) {
        if (o instanceof String s && s.length() > 0) {
            sink = s;
        } else {
            s = "and-else";
        }
        if (!(o instanceof String s) || s.isEmpty()) {
            s = "or-then";
        }
        if (o instanceof String s || (s = "or-rhs").isEmpty()) {
            sink += ":";
        }
        if (!(o instanceof String s) && (s = "and-rhs").isEmpty()) {
            sink += "!";
        }
    }

    void lambdaAfterIf(Object o) {
        if (o instanceof String s) {
            Runnable r = () -> sink = s;
            r.run();
        }
        s = "after-if";
    }

    static class BlankFinal {
        final String s;
        BlankFinal(Object o) {
            if (o instanceof String s) {
                if (s.isEmpty()) {
                    throw new IllegalArgumentException();
                }
            }
            s = "ok";
        }
    }

    public static void main(String[] args) {
        PatternDeadBindField p = new PatternDeadBindField();
        p.inElse("a");
        String r1 = p.sink + ":" + p.s;
        p.inElse(1);
        String r2 = p.s;
        p.inNegatedIf(1);
        String r3 = p.s;
        p.inNegatedIf("b");
        String r4 = p.sink;
        p.inAndOr(1);
        String r5 = p.s;
        p.inAndOr("");
        String r6 = p.s + ":" + p.sink;
        p.lambdaAfterIf("c");
        String r7 = p.sink + ":" + p.s;
        BlankFinal bf = new BlankFinal("d");
        System.out.println(r1 + " " + r2 + " " + r3 + " " + r4 + " " + r5 + " " + r6 + " " + r7 + " " + bf.s);
    }
}
