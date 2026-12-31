class A {
  static class B { private static final String G = "g"; private B() {} A mk() { return new A(this); } }
  static B n() { return new B(); }
  private A(B b) { "a".concat(B.G); }
}
