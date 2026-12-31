class A {
  static class B { private static final String G = "g"; B() {} }
  static void m(String s) {}
  static void f() { m("first"); m(B.G); }
}
