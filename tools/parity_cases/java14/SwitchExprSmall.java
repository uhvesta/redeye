class SwitchExprSmall {
    static int f(int i) { return switch (i) { case 1, 2 -> 10; default -> 0; }; }

    public static void main(String[] args) {
        System.out.println(f(1) + f(5));
    }
}
