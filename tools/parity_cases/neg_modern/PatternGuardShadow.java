class PatternGuardShadow {
    void m(Object o, Object y) {
        int x = 1;
        switch (o) {
            case String s when y instanceof Integer x -> { }
            default -> { }
        }
    }
}
