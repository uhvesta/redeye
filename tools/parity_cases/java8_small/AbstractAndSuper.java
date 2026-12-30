class AbstractAndSuper {
    static abstract class A { abstract int f(); int g() { return 10; } }
    static class B extends A { int f() { return super.g() + 1; } }

    public static void main(String[] args) {
        A a = new B();
        System.out.println(a.f());
    }
}
