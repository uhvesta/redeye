class SealedSwitch {
    sealed interface S { }
    record A(int v) implements S { }
    record B(int w) implements S { }
    static int f(S s) { return switch (s) { case A(int v) -> v; case B b -> b.w() * 10; }; }

    public static void main(String[] args) {
        System.out.println(f(new A(1)) + f(new B(2)));
    }
}
