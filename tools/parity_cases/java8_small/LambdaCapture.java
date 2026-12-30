class LambdaCapture {
    int f = 2;
    int go(int k) { java.util.function.IntSupplier s = () -> k + f; return s.getAsInt(); }

    public static void main(String[] args) {
        String s = "cap";
        Runnable r = () -> System.out.println(s);
        r.run();
        System.out.println(new LambdaCapture().go(3));
    }
}
