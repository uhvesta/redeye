class PatternLambdaShadow {
    void m(Object o) {
        int x = 1;
        Runnable r = () -> {
            if (o instanceof Integer x) {
                System.out.println(x);
            }
        };
    }
}
