class PatternFlowLabeledFinally {
    String s = "field";

    int labelWithBreak(Object o) {
        L: if (!(o instanceof String s)) {
            break L;
        }
        return s.length();
    }

    int alwaysConstant(Object o) {
        if (!(o instanceof String s)) {
            while (!false) {
                return -1;
            }
        }
        return s.length();
    }

    int doLabeledContinueOuter(Object o, boolean c) {
        outer: while (c) {
            if (!(o instanceof String s)) {
                do {
                    continue outer;
                } while (c);
            }
            return s.length();
        }
        return -2;
    }

    int doContinueSwallowedByFinally(Object o, boolean c) {
        if (!(o instanceof String s)) {
            do {
                try {
                    continue;
                } finally {
                    return -1;
                }
            } while (c);
        }
        return s.length();
    }

    int ifFinallyDiscardsBreak(Object o) {
        if (!(o instanceof String s)) {
            while (true) {
                try {
                    break;
                } finally {
                    return -1;
                }
            }
        }
        return s.length();
    }

    int whileFinallyDiscardsBreak(Object o) {
        while (!(o instanceof String s)) {
            try {
                break;
            } finally {
                return -1;
            }
        }
        return s.length();
    }

    int whileOuterLabeledBreak(Object o, boolean c) {
        L: {
            while (!(o instanceof String s)) {
                if (c) break L;
                return -1;
            }
            return s.length();
        }
        return 0;
    }

    int localClassFieldShadow(Object o) {
        class Inner {
            String s = "inner";
            int f(Object x) {
                if (x instanceof String s) {
                    return s.length();
                }
                return s.length();
            }
        }
        return new Inner().f(o);
    }

    public static void main(String[] args) {
        PatternFlowLabeledFinally p = new PatternFlowLabeledFinally();
        System.out.println(p.labelWithBreak("hi") + " " + p.labelWithBreak(1));
        System.out.println(p.alwaysConstant("hi") + " " + p.alwaysConstant(1));
        System.out.println(p.doLabeledContinueOuter("hi", true) + " " + p.doLabeledContinueOuter(1, false));
        System.out.println(p.doContinueSwallowedByFinally("hi", true) + " " + p.doContinueSwallowedByFinally(1, true));
        System.out.println(p.ifFinallyDiscardsBreak("hi") + " " + p.ifFinallyDiscardsBreak(1));
        System.out.println(p.whileFinallyDiscardsBreak("hi") + " " + p.whileFinallyDiscardsBreak(1));
        System.out.println(p.whileOuterLabeledBreak("hi", false) + " " + p.whileOuterLabeledBreak(1, true) + " " + p.whileOuterLabeledBreak(1, false));
        System.out.println(p.localClassFieldShadow("hi") + " " + p.localClassFieldShadow(1));
    }
}
