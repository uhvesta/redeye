class T {
    static void g(int a, String b) { }
    void f() {
        g("a", 1);
        g(1);
    }
}
