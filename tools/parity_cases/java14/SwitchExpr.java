class SwitchExpr {
    enum D { MON, TUE, SUN } static final int K = 3;
    static int days(D d) { return switch (d) { case MON, TUE -> 1; case SUN -> { int t = d.ordinal(); yield t * 10; } }; }
    static String str(String s) { return switch (s) { case "Aa", "BB" -> "hash"; case "c" -> { try { yield Integer.parseInt(s) + ""; } catch (NumberFormatException e) { yield "nfe"; } finally { System.out.print("fin "); } } default -> s.isEmpty() ? "empty" : "other"; }; }
    static double mixed(int i) { return switch (i) { case 0 -> 1; case 1 -> 2L; case 2 -> 'a'; case K -> 1.5f; default -> 2.5; }; }
    static int old(int i) { return switch (i) { case 1: case 2: System.out.print("fall "); case 3: yield 30; default: { yield -i; } }; }
    static void arrow(int i) { switch (i) { case 1, 2 -> System.out.println("one-two"); case 3 -> { System.out.println("three"); } case 4 -> throw new IllegalStateException("4"); default -> { } } }
    static int thrower(int i) { return switch (i) { case 0 -> 0; default -> throw new IllegalArgumentException("bad" + i); }; }
    static boolean cond(int i) { return switch (i) { case 0 -> true; case 1 -> false; default -> i > 5; }; }
    public static void main(String[] args) {
        for (D d : D.values()) System.out.print(days(d) + " "); System.out.println(str("Aa") + str("BB") + str("c") + str("") + str("q"));
        for (int i = 0; i < 5; i++) System.out.print(mixed(i) + " " + old(i) + " "); System.out.println(); arrow(1); arrow(3); arrow(9); try { arrow(4); } catch (IllegalStateException e) { System.out.println(e.getMessage()); }
        try { thrower(1); } catch (IllegalArgumentException e) { System.out.println(e.getMessage()); } if (cond(0) && !cond(1) && cond(6)) System.out.println("cond");
        int x = 1 + switch (args.length) { case 0 -> { int s = 0; for (int i = 0; i < 4; i++) { if (i == 2) continue; s += i; } yield s; } default -> 9; } * 2; System.out.println(x);
        System.out.println("a" + switch (x) { case 9 -> "nine"; default -> "no"; } + Math.max(5, switch (x) { case 9 -> { try { yield 7; } finally { x = 0; } } default -> 1; }) + x);
        Object o = switch (x) { case 0 -> 1; default -> "s"; }; System.out.println(o); byte b = switch (x) { case 0 -> 12; default -> 13; }; System.out.println(b); var v = switch (x) { case 0 -> 'c'; default -> 1; }; System.out.println(v);
        java.util.function.Supplier<String> sup = switch (x) { case 0 -> () -> "lam"; default -> String::new; }; System.out.println(sup.get()); int yield = 3; System.out.println(yield);
    }
}
