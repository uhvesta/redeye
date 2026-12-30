class T {
    void f() {
        try { throw new java.io.IOException(); } catch (Exception e) { throw e; }
    }
    void g() {
        try { throw new java.io.IOException(); } catch (Exception e) { e = new Exception(); throw e; }
    }
}
