class A<K> {
  interface Key {}
  static <K extends Key> void b(K key) {}
  static <K extends Key> void b(A<K> a) {}
  static <K extends Key> void f(A<K> a) { b(a); }
}
