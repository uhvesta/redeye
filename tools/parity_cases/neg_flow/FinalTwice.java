class T {
    final int x;
    T() { x = 1; x = 2; }
    void f() { final int y; y = 1; y = 2; for (;;) { final int z; z = 1; } }
    void g(boolean b) { final int q; while (b) { q = 1; } }
}
