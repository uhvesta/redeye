class Ps {
  void a(Object c) {
    outer: do {
      if (c instanceof String s) {
        in: for (int i = 0; i < 3; i++) { if (s.isEmpty()) continue in; if (i == 2) continue outer; s = "b"; }
      } else {
        Integer x = (Integer) c;
        al: while (true) { switch (x) { case 1: continue outer; case 2: break al; default: continue al; } }
      }
      c = c.toString();
    } while (c != null);
  }
  void b(Object c) {
    l: { if (!(c instanceof String s)) { if (c == null) break l; return; } s.trim(); }
    if (!(c instanceof Integer i)) { m: while (true) { if (c == null) break m; while (true) { break; } } } else { i.intValue(); }
    int i = 3;
    if (!(c instanceof Long k)) { n: while (true) { p: while (true) { if (c == null) return; continue n; } } }
    k.longValue();
  }
  void c(Object c) {
    w: while (!(c instanceof String s)) { while (true) { if (c == null) break; c = "a"; } }
    s.trim();
  }
  void d(Object c) {
    w: while (!(c instanceof String s)) { while (true) { if (c == null) break w; c = "a"; break; } }
    String s = "a"; s.trim();
  }
  int e(Object c) {
    if (!(c instanceof String s)) { do { if (c == null) return 1; } while (true); }
    if (!(c instanceof String t)) { q: do { return 1; } while (c != null); }
    return s.length() + t.length();
  }
}
