import java.util.function.*;

class LambdaVar {
    @interface A { }
    public static void main(String[] args) {
        BiFunction<Integer, Integer, Integer> f = (var a, final var b) -> a + b; System.out.println(f.apply(1, 2));
        Function<String, Integer> g = (@A var s) -> s.length(); System.out.println(g.apply("abc")); System.out.println(" x ".strip() + "ab".repeat(2) + "".isBlank());
    }
}
