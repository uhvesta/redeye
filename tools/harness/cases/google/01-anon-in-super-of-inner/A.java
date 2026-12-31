class A {
  interface Next { int next(int x); }
  class Base { Base(Next n) {} }
  class Inner extends Base {
    Inner() {
      super(new Next() { public int next(int x) { return x; } });
    }
  }
}
