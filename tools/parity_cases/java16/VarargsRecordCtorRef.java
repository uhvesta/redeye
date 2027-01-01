import java.util.Arrays;
import java.util.function.BiFunction;
import java.util.function.Function;
import java.util.function.Supplier;

class VarargsRecordCtorRef {
    record R(String... xs) {}

    public static void main(String[] args) {
        Supplier<R> f0 = R::new;
        Function<String, R> f1 = R::new;
        BiFunction<String, String, R> f2 = R::new;
        Function<String[], R> fa = R::new;

        R r0 = f0.get();
        R r1 = f1.apply("one");
        R r2 = f2.apply("a", "b");
        R ra = fa.apply(new String[] { "x", "y", "z" });

        System.out.println(Arrays.toString(r0.xs()) + " " + Arrays.toString(r1.xs()));
        System.out.println(Arrays.toString(r2.xs()) + " " + Arrays.toString(ra.xs()));
    }
}
