class PatternLabelOutOfScope {
    void withBreak(Object o) {
        L: if (!(o instanceof String s)) {
            break L;
        }
        System.out.println(s.length());
    }
}
