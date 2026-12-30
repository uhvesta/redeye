import java.util.*;

class SafeVarargsPrivate {
    @SafeVarargs private <T> List<T> of(T... ts) { return Arrays.asList(ts); }
    public static void main(String[] args) { System.out.println(new SafeVarargsPrivate().of("a", "b")); System.out.println(Optional.of(1).stream().count() + Set.of(5).iterator().next()); }
}
