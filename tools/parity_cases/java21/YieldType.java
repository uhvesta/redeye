import java.util.*; import java.util.function.*;
class YieldType {
  static <R> R get(Supplier<R> s) { return s.get(); } static <R> R id(R r) { return r; } static <R extends List<String>> R lst(Supplier<R> s) { return s.get(); }
  Map<String, ArrayList<String>> m; List<ArrayList<String>> l; ArrayList<String> al; ArrayList<String>[] arr; static class Box<T> { T f; T g() { return f; } } Box<ArrayList<String>> box;
  Collection<String> s1(int i) { return switch (i) { case 1 -> al; default -> l.get(0); }; }
  Collection<String> s2(int i) { return switch (i) { case 1 -> al; default -> id(al); }; }
  Collection<String> s3(int i) { return switch (i) { case 1 -> al; default -> box.f; }; }
  Collection<String> s4(int i) { return switch (i) { case 1 -> al; default -> lst(ArrayList<String>::new); }; }
  Collection<String> s5(int i) { Collection<String> c = switch (i) { case 1 -> al; default -> { yield id(al); } }; return c; }
  Object s6(int i) { return switch (i) { case 1 -> al; default -> id(al); }; }
  void take(Collection<String> c) { } void s7(int i) { take(switch (i) { case 1 -> al; default -> id(al); }); }
  Collection<String> s9(int i, boolean b) { return switch (i) { case 1 -> al; default -> b ? id(al) : l.get(0); }; }
  Collection<String> s10(int i) { return switch (i) { case 1 -> al; default -> (id(al)); }; }
  Collection<String> s11(int i) { return switch (i) { case 1 -> al; default -> (Collection<String>) id(al); }; }
  Collection<String> s12(int i, int j) { return switch (i) { case 1 -> al; default -> switch (j) { case 1 -> l.get(1); default -> id(al); }; }; }
  Supplier<Collection<String>> s14(int i) { return () -> switch (i) { case 1 -> al; default -> id(al); }; }
  <Q extends Collection<String>> Q s15(int i, Q q) { return switch (i) { case 1 -> q; default -> id(q); }; }
  Collection<String> c1(boolean b) { return b ? al : l.get(0); }
  Collection<String> c2(boolean b) { return b ? al : id(al); }
  Collection<String> c3(boolean b) { return b ? al : box.f; }
  Collection<String> r1() { return l.get(0); } Collection<String> r2() { return id(al); } Collection<String> r3() { return box.g(); }
}
