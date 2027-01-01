class SwitchString {
    static int stmt(String s) {
        switch (s) {
            case "alpha": return 1;
            case "beta": return 2;
            case "gamma": return 3;
            default: return 0;
        }
    }

    static int expr(String s) {
        return switch (s) {
            case "a", "b" -> 1;
            default -> 2;
        };
    }

    public static void main(String[] args) {
        System.out.println(stmt("beta") + "," + expr("a") + "," + expr("z"));
    }
}
