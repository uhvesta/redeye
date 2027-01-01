import java.util.function.*;

class LambdaRef {
    int f = 7;

    static IntUnaryOperator stat() {
        return x -> x + 1;
    }

    IntUnaryOperator cap(int k) {
        return x -> x + k + f;
    }

    static IntUnaryOperator nested() {
        IntUnaryOperator a = x -> x + 2;
        IntUnaryOperator b = x -> x + 3;
        return x -> a.applyAsInt(b.applyAsInt(x));
    }

    static Function<String, Integer> mrefStat() {
        return String::length;
    }

    static Supplier<StringBuilder> ctorRef() {
        return StringBuilder::new;
    }

    static Function<Integer, String[]> arrRef() {
        return String[]::new;
    }

    static IntUnaryOperator ser() {
        return (IntUnaryOperator & java.io.Serializable) x -> x * 2;
    }

    public static void main(String[] args) {
        LambdaRef self = new LambdaRef();
        System.out.println(stat().applyAsInt(1) + "," + self.cap(2).applyAsInt(3)
                + "," + nested().applyAsInt(4) + "," + mrefStat().apply("abc")
                + "," + ctorRef().get().length() + "," + arrRef().apply(2).length
                + "," + ser().applyAsInt(5));
    }
}
