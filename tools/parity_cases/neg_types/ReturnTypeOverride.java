class T {
    static class A { int f() { return 1; } static void s() { } void i() { } final void z() { } public void p() { } }
    static class B extends A {
        long f() { return 1; }
        void s() { }
        static void i() { }
        void z() { }
        void p() { }
    }
}
