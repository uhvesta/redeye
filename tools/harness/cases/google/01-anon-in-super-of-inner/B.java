class B {
  int f;
  interface N { int n(int x); }
  class Base { Base(N n) {} Base(Object o, int i) {} }
  class C1 extends Base { C1() { super(x -> x); } }
  class C4 extends Base { C4(int q) { super(new Object(), q); class L {} new L(); } }
  class C5 extends Base { C5(boolean b) { super(b ? new N() { public int n(int x) { return x; } } : null); } }
  class C6 { C6(N n) {} C6() { this(new N() { public int n(int x) { return x; } }); } }
}
