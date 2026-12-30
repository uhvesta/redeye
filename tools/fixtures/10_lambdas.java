import java.util.function.Function;
import java.util.function.IntBinaryOperator;

class Main {
    static String shout(String s) {
        return s.toUpperCase() + "!";
    }

    public static void main(String[] args) {
        int offset = 10;
        IntBinaryOperator adder = (a, b) -> a + b + offset;
        System.out.println("lambda:" + adder.applyAsInt(3, 4));

        Function<String, String> f1 = Main::shout;
        Function<String, Integer> f2 = String::length;
        System.out.println("mref1:" + f1.apply("hi"));
        System.out.println("mref2:" + f2.apply("redeye"));
    }
}
