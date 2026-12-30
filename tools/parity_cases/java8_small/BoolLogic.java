class BoolLogic {
    static boolean f(boolean a, boolean b) { return a && !b || b ^ a; }

    public static void main(String[] args) {
        System.out.println(f(true, true));
        System.out.println(f(true, false));
        System.out.println(f(false, true));
    }
}
