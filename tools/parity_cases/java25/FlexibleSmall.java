class FlexibleSmall {
    static class A { A(int x) { System.out.println(x); } }
    static class B extends A { B(int y) { int z = y + 1; super(z); } }

    public static void main(String[] args) {
        new B(1);
    }
}
