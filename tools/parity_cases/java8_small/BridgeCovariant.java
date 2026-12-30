class BridgeCovariant {
    static class A { Object f() { return "a"; } }
    static class B extends A { String f() { return "b"; } }

    public static void main(String[] args) {
        A a = new B();
        System.out.println(a.f());
    }
}
