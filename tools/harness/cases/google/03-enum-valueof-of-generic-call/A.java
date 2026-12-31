class A {
  enum Type { DAY }
  static <T> T first(T a, T b) { return a; }
  Object f(String s) { return Type.valueOf(first(s, "x")); }
}
