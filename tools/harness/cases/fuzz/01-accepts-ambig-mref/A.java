import java.util.function.*;
public class A {
    static int h(int x) { return x; }
    static String h(String s) { return s; }
    static void f(IntUnaryOperator x) {}
    static void f(Function<String, Integer> x) {}
    public static void main(String[] args) { f(A::h); }
}
