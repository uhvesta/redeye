class S1 { void d(Object c) { w: while (!(c instanceof String s)) { while (true) { if (c == null) break w; c = "a"; break; } } String t = "a"; t.trim(); }
 void e(Object c) { while (!(c instanceof String s)) { if (c == null) break; c = "a"; } String t = "a"; t.trim(); }
 void f(Object c) { w: while (!(c instanceof String s)) { c = "a"; } String t = "a"; t.trim(); }
 void g(Object c) { w: while (!(c instanceof String s)) { c = "a"; while (true) { if (c == null) break; } } String t = "a"; t.trim(); }
 void h(Object c) { w: x: while (!(c instanceof String s)) { c = "a"; while (true) { if (c == null) break w; } } String t = "a"; t.trim(); }
 void i(Object c) { w: x: while (!(c instanceof String s)) { c = "a"; while (true) { if (c == null) break x; } } String t = "a"; t.trim(); }
 void j(Object c) { w: { while (!(c instanceof String s)) { c = "a"; while (true) { if (c == null) break w; } } String t = "a"; t.trim(); } String t = "a"; t.trim(); }
 void k(Object c) { w: do { c = "a"; while (true) { if (c == null) break w; } } while (!(c instanceof String s)); String t = "a"; t.trim(); }
 void l(Object c) { w: for (; !(c instanceof String s);) { c = "a"; while (true) { if (c == null) break w; } } String t = "a"; t.trim(); } }
