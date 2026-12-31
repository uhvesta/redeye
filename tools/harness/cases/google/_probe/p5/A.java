class A {
  static class B { private String u; private B() {} static final Object P = null; A mk() { return new A(this); } }
  static B n() { return new B(); }
  private A(B b) { Object o = B.P; o = b.u; }
}
