import java.util.*; import java.util.stream.*;
class A {
  interface Key<T> {}
  interface Bld { <T> Bld put(Key<T> k, T v); Bld put(Key<Long> k, int v); }
  void f(Bld b, Key<List<String>> k, Stream<Integer> s) {
    b.put(k, s.map(Integer::toHexString).collect(Collectors.toList()));
  }
}
