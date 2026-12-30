class PatternSwitchSmall {
    static String f(Object o) { return switch (o) { case Integer i -> "i" + i; case String s -> s; default -> "d"; }; }

    public static void main(String[] args) {
        System.out.println(f(1) + f("s") + f(2.0));
    }
}
