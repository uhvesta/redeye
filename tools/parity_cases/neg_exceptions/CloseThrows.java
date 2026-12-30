class T {
    void f(AutoCloseable c) {
        try (AutoCloseable d = c) { }
    }
    void g() { try (String s = "") { } }
}
