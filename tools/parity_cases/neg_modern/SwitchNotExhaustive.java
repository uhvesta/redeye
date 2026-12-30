class T {
    enum E { A, B }
    int f(E e) { return switch (e) { case A -> 1; }; }
    int g(int i) { return switch (i) { case 1 -> 1; }; }
}
