class SwitchQualifiedEnumLabel {
    enum E { A, B }
    static int f(E e) {
        switch (e) { case E.A: return 1; case E.B: return 2; }
        return 0;
    }
}
