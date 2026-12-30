class T {
    static void g(Integer a, Object b) { }
    static void g(Object a, Integer b) { }
    void f() {
        g(1, 1);
    }
}
