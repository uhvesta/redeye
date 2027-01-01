class Nf {
  String a(boolean z) { return "a" + (true ? null : null); }
  String b(boolean z) { return "a" + (null); }
  String c(boolean z) { return "a" + (z ? null : null) + (z ? null : z ? null : null); }
  String d(boolean z) { String s = "a"; s += z ? null : null; s += (true ? null : null); s += null; return s; }
}
