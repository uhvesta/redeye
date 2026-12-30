class T {
    void f(Object o) {
        if (o instanceof String s || s.isEmpty()) { }
        if (!(o instanceof Integer i)) { i = 1; }
    }
}
