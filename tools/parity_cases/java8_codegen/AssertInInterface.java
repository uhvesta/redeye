class Ak {
  interface M {
    default void d(int i) {
      Runnable r = () -> { assert i > 3; };
      assert i > 4;
    }
    String S =
      "x".trim();
  }
  static class In {
    int k = 3;
    int j =
      5;
  }
  static class Io {
    int k;
  }
  interface L { static void d(int i) { assert i > 9 : i; } }
  class N { int c = 3; void d() { assert c == 3; } class O { } }
}
