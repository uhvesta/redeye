import java.util.*; import java.util.function.*;
class ManyBounds {
  interface F { } static abstract class Abs { } static final class P extends Abs implements F { } static final class O extends Abs implements F { }
  static void f(F f) { } static void b(Abs a) { } static void o(Object o) { }
  void a(List<String> l, ArrayList<F> to) { l.stream().map(s -> { if (s == null) { return new P(); } return new O(); }).forEach(to::add); }
  void e(List<String> l) { l.stream().map(s -> s == null ? new P() : new O()).forEach(ManyBounds::b); }
  void g(List<String> l) { l.stream().map(s -> s == null ? new P() : new O()).forEach(ManyBounds::o); }
  void i(List<String> l) { l.stream().map(s -> { if (s == null) { return new P(); } return new O(); }).filter(Objects::nonNull).map(String::valueOf).forEach(ManyBounds::o); }
  void j() { List.of(1, "a").forEach(ManyBounds::o); }
  void k(Integer i, String t, boolean b) { Arrays.asList(i, t).forEach(System.out::println); Optional.of(b ? i : t).ifPresent(ManyBounds::o); }
  void m(List<Integer> x, List<String> y, boolean b) { (b ? x : y).forEach(ManyBounds::o); }
  void n(E1 a, E2 b) { List.of(a, b).forEach(ManyBounds::o); List.of(a, b).stream().map(Object::toString).forEach(ManyBounds::o); List.of(a, b).stream().map(Enum::name).forEach(ManyBounds::o); }
  enum E1 { A } enum E2 { B }
  void p(List<String> l, ArrayList<Abs> to, Set<Object> t3) { l.stream().map(s -> s == null ? new P() : new O()).forEach(to::add); l.stream().map(s -> s == null ? new P() : new O()).forEach(t3::add); }
}
