class B {
  interface Next { int next(int x); }
  static class Base { Base(Next n) {} }
  class Inner extends Base { Inner() { super(new Next() { public int next(int x) { return x; } }); } }
}
