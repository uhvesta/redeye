class A {
  int f;
  class Base { Base(Runnable r) {} }
  class In extends Base { In() { super(() -> System.out.println(f)); } }
}
