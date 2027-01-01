package q;
class K7 extends K7S { static class B { private static final int G = 1; private final int I = 2; static final int V = 1; } static B b() { return null; } K7 me() { return this; } final int N = 4; private final int PN = 5; private static final int PS = 6;
 class A1 { int j = b().G; }
 class A2 { int j = b().V; }
 class A3 { int j = b().I; }
 class A4 { int j = me().W; }
 class A5 { int j = K7.super.W; }
 class A6 { int j = K7.super.C; }
 class A7 { int j = K7.this.PS; }
 class A8 { int j = K7.this.PN; }
 class A9 { int j = PN + PS; }
 class B1 extends K7 { int j = B1.super.W; }
 class B2 extends K7 { int j = super.C; }
 class B3 extends K7 { int j = B3.super.IW; int k = super.IW; }
 class B4 { int j = K7.super.IW; }
 class B5 { int j = K7.this.IW; }
 class B6 { int j = K7.this.IC; }
 class B7 { int j = K7.super.IC; int k = IC; }
 class B8 extends K7 { int j = B8.super.C; }
 class B9 { void m(B x) { int i = x.G + x.V; } }
}
class K7S extends p.S { static final int W = 7; final int IW = 8; }
