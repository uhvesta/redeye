class IntersectionOverrideMismatch {
    interface A {}
    interface B {}
    interface C {}

    static class Base {
        <T extends A & B> void m(T x) {}
    }

    static class Sub extends Base {
        <T extends A & C> void m(T x) {}
    }
}
