class MethodRefCtor {
    public static void main(String[] args) {
        java.util.function.Supplier<StringBuilder> f = StringBuilder::new;
        System.out.println(f.get().append("x"));
        java.util.function.IntFunction<String[]> a = String[]::new;
        System.out.println(a.apply(2).length);
    }
}
