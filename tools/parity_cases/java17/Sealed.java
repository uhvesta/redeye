class Sealed {
    sealed interface Shape permits Circle, Square, Poly { } record Circle(double r) implements Shape { } static final class Square implements Shape { double s = 2; } static non-sealed class Poly implements Shape { } static class Tri extends Poly { }
    sealed static abstract class Implicit { abstract int v(); } static final class One extends Implicit { int v() { return 1; } } static final class Two extends Implicit { int v() { return 2; } }
    sealed interface Fn { int go(int x); } record Add(int n) implements Fn { public int go(int x) { return x + n; } } enum Op implements Fn { NEG { public int go(int x) { return -x; } }, ID { public int go(int x) { return x; } } }
    static double area(Shape s) { if (s instanceof Circle c) return c.r() * 3; if (s instanceof Square q) return q.s * q.s; return 0; }
    public static void main(String[] args) { System.out.println(area(new Circle(1)) + area(new Square()) + area(new Tri())); System.out.println(new One().v() + new Two().v() + new Add(2).go(3) + Op.NEG.go(4)); System.out.println(Shape.class.isSealed() + " " + Shape.class.getPermittedSubclasses().length + Implicit.class.getPermittedSubclasses().length + Op.class.isSealed()); int sealed = 1, permits = 2, record = 3; System.out.println(sealed + permits - record); }
}
