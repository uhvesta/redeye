class A {
  static class B { String u; private String v; A build() { v = "s"; return new A(this); } }
  private final String t;
  private A(B b) { t = b.v; }
  private static void chk(Object... o) {}
}
