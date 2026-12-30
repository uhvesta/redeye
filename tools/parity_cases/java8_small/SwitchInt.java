class SwitchInt {
    static int f(int x) { switch (x) { case 1: return 10; case 2: return 20; default: return 0; } }

    public static void main(String[] args) {
        System.out.println(f(1));
        System.out.println(f(2));
        System.out.println(f(3));
    }
}
