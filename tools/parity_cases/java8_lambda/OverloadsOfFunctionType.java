import java.util.function.Supplier;

class OverloadsOfFunctionType {
    interface Tags {}
    interface Provider<T> {
        T with(Iterable<String> tags);
        default T with(String... tags) { return null; }
        static <U> U with(U u) { return u; }
    }
    interface Sub<T> extends Provider<T> { default T with(Tags tags) { return null; } }
    interface Named extends Provider<String> { String with(Iterable<String> tags); default String with(Tags tags) { return ""; } }
    interface Factory<T, A> { A create(T t); default A create(Supplier<? extends T> s) { return create(s.get()); } }

    Provider<String> a() { return t -> "a"; }
    Sub<String> b() { return t -> "b"; }
    Named c() { return t -> "c"; }
    Factory<String, Integer> d() { return Integer::valueOf; }
    Factory<Object, String> e() { return Object::toString; }
}
