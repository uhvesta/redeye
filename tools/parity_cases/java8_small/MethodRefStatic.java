class MethodRefStatic {
    public static void main(String[] args) {
        java.util.function.Function<String, Integer> f = Integer::parseInt;
        System.out.println(f.apply("5") + 1);
    }
}
