import java.lang.annotation.*;
class Ct {
  @Retention(RetentionPolicy.RUNTIME) @Target(ElementType.TYPE_USE) @interface T { int value(); }
  @Target({ElementType.TYPE_USE, ElementType.LOCAL_VARIABLE, ElementType.PARAMETER}) @interface U { int value(); }
  int a(int k) { try { if (k == 1) return 1; k++; if (k == 2) return 2; k++; } catch (@T(1) RuntimeException e) { k = 3; } catch (@T(2) Error e) { k = 4; } finally { k++; } return k; }
  void b(int k) { try { k = 1; } catch (@T(1) RuntimeException e) { try { k++; } catch (@T(2) Error e2) { } } catch (final @T(3) @U(4) StackOverflowError | java.lang.@T(7) @T2(6) AssertionError e) { try { k--; } catch (@T(8) Error f) { } } }
  void c(int k) { try { } catch (@T(1) RuntimeException e) { } try { k++; } catch (@T(2) RuntimeException e) { } }
  void d(int k) { while (k > 0) { try { if (k == 3) continue; if (k == 4) break; k++; } catch (@T(1) RuntimeException | @T(2) Error e) { k--; } finally { k += 2; } } }
  void e(int k) { try { try { k++; } finally { k--; } } catch (@U(1) RuntimeException e) { Object o = (@T(2) Object) "" ; } Object p = (@T(3) Object) "z"; }
  @Target(ElementType.TYPE_USE) @interface T2 { int value(); }
  void f(int k) { try { k++; } finally { try { k--; } catch (@T(1) RuntimeException e) { k = 1; } } }
  static int s; static { try { s++; } catch (@T(1) RuntimeException e) { } }
  int i; { try { i++; } catch (@T(1) RuntimeException e) { } }
  Runnable r = () -> { try { i++; } catch (@T(1) RuntimeException e) { } };
  void g(String x) { switch (x) { case "a" -> { try { i++; } catch (@T(1) RuntimeException e) { e.toString(); } } default -> { } } }
  void h(java.io.Reader q) throws Exception { try (q) { i++; } catch (@T(1) RuntimeException e) { } finally { i--; } }
}
