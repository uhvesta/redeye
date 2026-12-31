class A {
  static String s;
  static class B { A build() { return new A(this); } }
  private A(B b) { s = "x"; }
  static B nb() { return new B(); }
}
