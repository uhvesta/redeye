class SwitchExprYield {
    static String f(String s) { return switch (s) { case "a": yield "A"; default: { String t = s + "!"; yield t; } }; }

    public static void main(String[] args) {
        System.out.println(f("a") + f("b"));
    }
}
