class SealedSmall {
    sealed interface S permits A, B { }
    record A() implements S { }
    static final class B implements S { }

    public static void main(String[] args) {
        S s = new B();
        System.out.println(s instanceof A);
        System.out.println(S.class.getPermittedSubclasses().length);
    }
}
