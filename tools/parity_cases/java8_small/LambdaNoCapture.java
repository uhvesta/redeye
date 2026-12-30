class LambdaNoCapture {
    public static void main(String[] args) {
        java.util.function.IntUnaryOperator f = x -> x + 1;
        System.out.println(f.applyAsInt(4));
        Runnable r = () -> System.out.println("run");
        r.run();
    }
}
