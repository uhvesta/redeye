class A<K> {
  interface Key {}
  static class B<K extends Key> {
    B(K key) {}
    B(A<K> a) {}
  }
  static <K extends Key> B<K> f(A<K> a) { return new B<>(a); }
}
