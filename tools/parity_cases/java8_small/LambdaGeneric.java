class LambdaGeneric {
    public static void main(String[] args) {
        java.util.function.Function<String, Integer> f = s -> s.length();
        System.out.println(f.apply("abc") + 1);
        java.util.function.BiFunction<Integer, Integer, Integer> g = (a, b) -> a * b;
        System.out.println(g.apply(3, 4));
    }
}
