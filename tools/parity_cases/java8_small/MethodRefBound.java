class MethodRefBound {
    public static void main(String[] args) {
        java.util.function.Consumer<Object> f = System.out::println;
        f.accept("x");
        f.accept(1);
    }
}
