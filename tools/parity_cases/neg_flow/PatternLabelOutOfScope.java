class PatternLabelOutOfScope {
    void withoutBreak(Object o) {
        L: if (!(o instanceof String s)) {
            return;
        }
        System.out.println(s.length());
    }
}
