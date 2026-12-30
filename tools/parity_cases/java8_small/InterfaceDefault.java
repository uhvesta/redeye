class InterfaceDefault {
    interface I { default int f() { return 8; } static int g() { return 9; } }
    static class A implements I { }

    public static void main(String[] args) {
        System.out.println(new A().f() + I.g());
    }
}
