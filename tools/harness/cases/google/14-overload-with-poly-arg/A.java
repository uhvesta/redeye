import java.util.*; import java.util.stream.*;
class A {
  interface Key<T> {}
  interface Bld {
    <T> Bld put(Key<T> k, T v);
    <T> Bld put(Key<List<T>> k, T... v);
  }
  void f(Bld b, Key<List<String>> k, Stream<Integer> s) {
    b.put(k, s.map(Integer::toHexString).collect(Collectors.toList()));
  }
}
