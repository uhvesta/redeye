class AnonNoCapture {
    interface F { int f(); }

    public static void main(String[] args) {
        F f = new F() { public int f() { return 6; } };
        System.out.println(f.f());
        System.out.println(f.getClass().getName());
    }
}
