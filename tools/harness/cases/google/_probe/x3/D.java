class D {
  interface Next { int next(int x); }
  class Inner { Inner(Next n) {} 
   Inner() { this(new Next() { public int next(int x) { return x; } }); }
  Next f() { return new Next() { public int next(int x) { return x; } }; } }
}
