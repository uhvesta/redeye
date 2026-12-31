class C {
  interface Next { int next(int x); }
  C(Next n) {}
  C() { this(new Next() { public int next(int x) { return x; } }); }
}
