class K8 extends K8S { static boolean f() { return false; } static class B { static final int G = 1; static final boolean F = false, T = true; } static class D { static final int G = 1; } static final int O = 1;
 class A1 { int j = IW; }
 class A2 { int j = W; }
 class A3 { boolean j = B.F && f(); }
 class A4 { boolean j = B.G == 2 && f(); }
 class A5 { boolean j = B.G == 2 && D.G == 1 && f(); }
 class A6 { boolean j = (B.F) && f(); }
 class A7 { boolean j = !B.T && f(); }
 class A8 { boolean j = B.T && f(); }
 class A9 { boolean j = B.G == 1 && f(); }
 class B1 { boolean j = B.G == 1 || f(); }
 class B2 { boolean j = B.F && D.G == 1 && f(); }
 class B3 { void m() { while (B.F && f()) { int k; } } }
 class B4 { void m() { while (B.G == 2 && f()) { int k; } } }
 class B5 { boolean j = O == 2 && f() && f(); }
 class B6 { boolean j = B.G == 2 && f() && f(); }
 class B7 { boolean j = B.G == 2 && f() || f(); }
 class B8 { boolean j = B.G == 1 && D.G == 1 && f(); }
 class B9 { boolean j = B.G == 1 && D.G == 2 && f(); }
 class C1 { boolean j = (B.G == 2 || D.G == 2) && f(); }
 class C2 { boolean j = !(B.G == 1 && D.G == 1) && f(); }
 class C3 { void m() { boolean a = f(); a = B.G == 2 && a; if (B.G == 2 && a) f(); if (a || D.G == 2 && f()) f(); } }
 class C4 { boolean j = B.G + D.G == 2 || f(); }
 class C5 { void m() { if (f() && (B.G == 2 && D.G == 1)) f(); } }
 class C6 { void m() { if (f() && (B.G == 2 && f())) f(); } }
}
class K8S { static final int W = 7; final int IW = 8; }
