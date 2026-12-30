class T {
    int x;
    void inst() { }
    class In { }
    static void f() {
        x = 1;
        inst();
        new In();
        Object o = this;
    }
}
