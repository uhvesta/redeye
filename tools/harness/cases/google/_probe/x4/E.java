class E {
  interface Next { int next(int x); }
  class Mid { class Inner { Inner(Next n) {} 
   Inner() { this(new Next() { public int next(int x) { return x; } }); }
   Inner(int i) { this(new Next() { int k = i; public int next(int x) { class L {} return x+i+new L().hashCode(); } }); }
  } }
}
