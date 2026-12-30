class T {
    void f() {
        while (true) { }
        System.out.println();
    }
    void g() { while (false) { f(); } }
    void h() { throw new RuntimeException(); }
}
