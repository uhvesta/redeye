class UnnamedVars {
    static int f(Object o) {
        try {
            var _ = o.toString();
            if (o instanceof String _) return 1;
            return switch (o) {
                case Integer _ -> 2;
                default -> 3;
            };
        } catch (Exception _) {
            return -1;
        }
    }

    static java.util.function.BiFunction<Integer, Integer, Integer> lam() {
        return (a, _) -> a + 1;
    }

    static int loop(int[] arr) {
        int c = 0;
        for (int _ : arr) c++;
        return c;
    }

    public static void main(String[] args) {
        System.out.println(f("a") + "," + f(5) + "," + lam().apply(3, 9) + "," + loop(new int[] { 1, 2 }));
    }
}
