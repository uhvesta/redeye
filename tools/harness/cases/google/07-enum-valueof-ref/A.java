import java.util.function.*;
class A {
  enum E { X }
  static <T, U> void m(T t, Function<T, U> f, Consumer<U> c) {}
  void set(E e) {}
  void f(String s) { m(s, E::valueOf, this::set); }
}
