class IfElse {
    static String f(int x) { if (x < 0) return "neg"; else if (x == 0) return "zero"; return "pos"; }

    public static void main(String[] args) {
        System.out.println(f(-1));
        System.out.println(f(0));
        System.out.println(f(1));
    }
}
