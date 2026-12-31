class B {
  int f; void g() {}
  class In {
    int h; Runnable r = () -> g();
    In(int x) { r = () -> System.out.println(f + h + x); }
    In() { r = () -> { Runnable q = () -> g(); q.run(); }; }
    In(long l) { r = B.this::g; }
    In(char c) { r = new Runnable() { public void run() { g(); } }; }
    { r = () -> g(); }
  }
}
