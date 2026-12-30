class SwitchString {
    static int f(String s) { switch (s) { case "Aa": return 1; case "BB": return 2; default: return 0; } }

    public static void main(String[] args) {
        System.out.println(f("Aa"));
        System.out.println(f("BB"));
        System.out.println(f("C"));
    }
}
