class T {
    void f() {
        for (;;) {
            break;
            f();
        }
    }
    void g(int i) { do { continue; } while (i > 0); }
}
