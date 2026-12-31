import java.lang.annotation.*;
import java.util.*;
class Ld<T> {
  @Retention(RetentionPolicy.RUNTIME) @Target(ElementType.TYPE_USE) @interface A { int value(); }
  void a() { class L { @A(1) L x; List<@A(2) L> y; class P { @A(3) P p; @A(4) L l; } @A(5) L m(@A(6) P p) { return (@A(7) L) null; } } Object o = new @A(8) L(); class G<V> { @A(9) G<@A(10) V> g; L.@A(11) P s; } }
  static void b() { class L { @A(1) L x; class P { @A(3) P p; } } class M extends @A(2) L { } Object o = new @A(8) L(); }
  class I { void c() { class L { @A(1) L x; @A(2) I i; class P { @A(3) P p; } } Object o = new @A(8) L(); } }
  Object f = new Object() { class P { @A(1) P p; } @A(2) P q; };
  void d() { Runnable r = () -> { class L { @A(1) L x; } @A(2) L l = new @A(3) L(); }; record R(@A(4) R r) { } interface F { @A(5) F f(); } enum E { X; @A(6) E e; } }
  static Object g = new Object() { class P { @A(1) P p; } @A(2) P q; };
  Ld() { this(new Object() { class P { @A(1) P p; } @A(2) P q; }); }
  Ld(Object o) { }
}
