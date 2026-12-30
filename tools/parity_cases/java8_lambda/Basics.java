import java.util.function.*;

class Basics {
    interface TriFn<A, B, C, R> { R apply(A a, B b, C c); }
    interface IntOp { int op(int a, int b); }

    static int twice(IntUnaryOperator f, int x) { return f.applyAsInt(f.applyAsInt(x)); }

    public static void main(String[] args) {
        IntOp add = (a, b) -> a + b;
        IntOp mul = (int a, int b) -> { return a * b; };
        System.out.println(add.op(3, 4) + " " + mul.op(3, 4));
        System.out.println(twice(x -> x * x, 3));
        TriFn<String, Integer, Long, String> t = (a, b, c) -> a + b + c;
        System.out.println(t.apply("s", 1, 2L));
        Runnable r = () -> System.out.println("run");
        r.run();
        Supplier<Supplier<String>> nested = () -> () -> "nested";
        System.out.println(nested.get().get());
        Function<Integer, Function<Integer, Integer>> curried = a -> b -> a - b;
        System.out.println(curried.apply(10).apply(3));
        BiFunction<Integer, Integer, Integer> boxed = (a, b) -> a * b;
        System.out.println(boxed.apply(6, 7));
        Consumer<String> discard = String::length;
        discard.accept("ignored");
    }
}
