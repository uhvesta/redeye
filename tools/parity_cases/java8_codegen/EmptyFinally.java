class Ef { boolean b() { return true; } void x() {}
 void a() { Object o = null; while (b()) { try { if (o == null) { o = new Object(); } } finally { /* */ } } }
 void b2() { while (b()) { if (b()) { x(); } } }
 void c() { while (b()) { try { if (b()) x(); } finally { ; } } }
 void d() { while (b()) { try { if (b()) x(); } finally { x(); } } }
 void e() { while (b()) { try { if (b()) x(); } catch (RuntimeException e) { } } }
 void f() { while (b()) { try { if (b()) x(); } catch (RuntimeException e) { } finally { } } }
 void g() { for (;;) { try { if (b()) x(); else b(); } finally { } } }
 void h() { while (b()) { { if (b()) x(); } } }
 void i() { while (b()) { synchronized (this) { if (b()) x(); } } }
 void j() { while (b()) { try { while (b()) x(); } finally { } } }
 void k() { do { try { if (b()) x(); } finally { } } while (b()); }
 void l() { try { if (b()) x(); } finally { } }
 int m() { while (true) { try { if (b()) return 1; } finally { } } }
 void n() { while (b()) { try { if (b()) x(); } finally { } x(); } }
 void o() { while (b()) { try { try { if (b()) x(); } finally { } } finally { } } }
 void p() { while (b()) { try { if (b()) continue; if (b()) break; } finally { } } }
}
class Ef2 { void x() {} int q; void a(int i) { try {
   x();
   int k = i;
   x();
   }
   finally {
   }
   int z = 2; }
 void b() { try { } finally { } x(); } int c() { try { return q; } finally { } } int d() { while (true) { try { q++; break; } finally { } } return q; }
 void e() { try { int a = 3; } finally { } { int b = 2; } int c = 3; } void f() { if (q > 1) try { x(); } finally { } else x(); }
 void g() { try { if (q == 2) x(); }
   finally { }
 } }
