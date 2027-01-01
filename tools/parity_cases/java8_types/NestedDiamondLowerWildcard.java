import java.util.Collections;
import java.util.List;

public class NestedDiamondLowerWildcard {
    static class Pair<B, A extends B> {
        final B first;
        final A second;

        Pair(B first, A second) {
            this.first = first;
            this.second = second;
        }
    }

    static class Tup<A, B> {
        final A first;
        final B second;

        Tup(A first, B second) {
            this.first = first;
            this.second = second;
        }
    }

    static class Box<T> {
        final T value;

        Box(T value) {
            this.value = value;
        }
    }

    static class SubBox<T> extends Box<T> {
        SubBox(T value) {
            super(value);
        }
    }

    static <B, A extends B> Pair<B, A> mk() {
        return new Pair<B, A>(null, null);
    }

    static <U> Pair<U, ?> mkWild() {
        return new Pair<U, U>(null, null);
    }

    static <U> Tup<String, U> mkStr() {
        return new Tup<String, U>("s", null);
    }

    static <U> Tup<List<U>, String> mkNested() {
        return new Tup<List<U>, String>(Collections.<U>emptyList(), "n");
    }

    static <U> Tup<Pair<U, ?>, String> mkNestedWild() {
        Pair<U, ?> p = mkWild();
        return new Tup<Pair<U, ?>, String>(p, "w");
    }

    public static void main(String[] args) {
        Box<Pair<Number, ? extends Integer>> b0 = new Box<>(mk());
        Box<Pair<Number, ?>> b1 = new Box<>(mkWild());
        Box<Tup<String, Number>> b2 = new Box<>(mkStr());
        Box<Tup<List<Integer>, String>> b3 = new Box<>(mkNested());
        Box<Tup<Pair<Number, ?>, String>> b4 = new Box<>(mkNestedWild());
        Box<Pair<Number, ?>> b5 = new SubBox<>(mkWild());
        Box<Box<Pair<Number, ?>>> b6 = new Box<>(new Box<>(mkWild()));
        System.out.println(
                (b0.value != null) + ":"
                        + (b1.value != null) + ":"
                        + b2.value.first + ":"
                        + b3.value.first.size() + ":"
                        + b4.value.second + ":"
                        + (b5.value != null) + ":"
                        + (b6.value.value != null));
    }
}
