class A {
  int f;
  interface N { int n(int x); }
  class Base { Base(N n) {} }
  class In extends Base { In() { super(new N() { public int n(int x) { return x + f; } }); } }
}
