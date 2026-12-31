class A {
  private void on(Throwable t) {}
  interface F<T> { void f(T t); }
  static void run(F<Throwable> f) {}
  class In {
    void g() { run(A.this::on); }
  }
}
