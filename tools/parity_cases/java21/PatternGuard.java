class PatternGuard {
    static String f(Object o) { return switch (o) { case Integer i when i > 5 -> "big"; case Integer i -> "small"; case null -> "null"; default -> "d"; }; }

    public static void main(String[] args) {
        System.out.println(f(9) + f(1) + f(null) + f(""));
    }
}
