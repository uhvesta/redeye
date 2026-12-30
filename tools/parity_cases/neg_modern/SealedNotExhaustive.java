class T {
    sealed interface S permits A, B { }
    record A() implements S { }
    record B() implements S { }
    int f(S s) { return switch (s) { case A a -> 1; }; }
    void g(S s) { switch (s) { case B b -> { } } }
}
