class MethodRefUnbound {
    public static void main(String[] args) {
        java.util.function.Function<String, Integer> f = String::length;
        System.out.println(f.apply("abc"));
    }
}
