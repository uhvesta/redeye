class A {
  int f;
  class In {
    Runnable r;
    In(int x) { r = () -> System.out.println(f + x); }
  }
}
