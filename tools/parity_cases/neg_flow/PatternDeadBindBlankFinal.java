class PatternDeadBindBlankFinal {
    final String s;

    PatternDeadBindBlankFinal(Object o) {
        if (o instanceof String s) { }
        System.out.println(s);
        s = "a";
        s = "b";
    }
}
