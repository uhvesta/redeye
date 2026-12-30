class T {
    record P(int x, int y) { }
    void f(Object o) {
        if (o instanceof P(int x)) { }
        if (o instanceof P(String s, int y)) { }
    }
}
