import java.util.*; import java.util.stream.*;
class A {
  interface N {}
  static class M implements N {}
  Set<N> f(Set<N> a, Set<M> b) {
    return Stream.of(a.stream(), b.stream()).flatMap(s -> s).collect(Collectors.toSet());
  }
}
