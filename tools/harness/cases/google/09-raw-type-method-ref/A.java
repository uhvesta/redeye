import java.util.*; import java.util.stream.*;
class A {
  interface K<T> { String key(); }
  @SuppressWarnings("rawtypes") static Set<K> r;
  static Set<String> g() { return r.stream().map(K::key).collect(Collectors.toCollection(HashSet::new)); }
}
