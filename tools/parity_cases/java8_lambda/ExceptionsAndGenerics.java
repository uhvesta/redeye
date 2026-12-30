import java.io.IOException;
import java.util.*;
import java.util.concurrent.Callable;
import java.util.function.*;
import java.util.stream.*;

class ExceptionsAndGenerics {
    interface Thrower<E extends Exception> { void run() throws E; }
    static <E extends Exception> void call(Thrower<E> t) throws E { t.run(); }
    static <T> T sneak(Callable<T> c) { try { return c.call(); } catch (Exception e) { return null; } }
    static <A, B, C> Function<A, C> compose(Function<? super A, ? extends B> f, Function<? super B, ? extends C> g) { return a -> g.apply(f.apply(a)); }

    public static void main(String[] args) {
        try {
            call(() -> { throw new IOException("io"); });
        } catch (IOException e) {
            System.out.println(e.getMessage());
        }
        call(() -> System.out.println("no throw"));
        System.out.println(sneak(() -> "v"));
        System.out.println(compose((String s) -> s.length(), n -> n * 2).apply("four"));
        Map<Integer, List<String>> byLen = Stream.of("a", "bb", "cc", "ddd").collect(Collectors.groupingBy(String::length, TreeMap::new, Collectors.toList()));
        System.out.println(byLen);
        System.out.println(IntStream.rangeClosed(1, 5).mapToObj(i -> i % 2 == 0 ? "e" + i : "o" + i).collect(Collectors.joining(",", "[", "]")));
        List<String> l = Arrays.asList("pear", "fig", "apple");
        l.sort(Comparator.comparing(String::length).thenComparing(Comparator.reverseOrder()));
        System.out.println(l);
        System.out.println(Stream.of(1, 2, 3).reduce(0, (a, b) -> a + b));
        System.out.println(Stream.of(1, 2, 3).mapToInt(x -> x).sum());
        Optional<String> o = l.stream().filter(s -> s.startsWith("f")).findFirst();
        System.out.println(o.map(s -> s + "?").orElseGet(() -> "none"));
    }
}
