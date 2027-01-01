class T {
    enum E1 { A, B }
    enum E2 { C }
    void f(E1 e) {
        switch (e) { case E2.C: break; }
    }
}
