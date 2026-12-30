class T {
    int f(Object o) {
        return switch (o) {
            case CharSequence c -> 1;
            case String s -> 2;
            default -> 3;
        };
    }
    int g(Object o) { return switch (o) { default -> 1; case Integer i -> 2; }; }
}
