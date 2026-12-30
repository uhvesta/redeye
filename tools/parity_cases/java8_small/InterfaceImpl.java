class InterfaceImpl {
    interface I { int f(int x); }
    static class A implements I { public int f(int x) { return x + 1; } }

    public static void main(String[] args) {
        I i = new A();
        System.out.println(i.f(4));
    }
}
