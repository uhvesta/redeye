class UnnamedLambda {
    public static void main(String[] args) {
        java.util.function.BinaryOperator<Integer> f = (a, _) -> a;
        System.out.println(f.apply(1, 2));
    }
}
