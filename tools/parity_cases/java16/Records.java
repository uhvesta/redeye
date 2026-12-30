import java.lang.annotation.*;
import java.util.*;

class Records {
    @Retention(RetentionPolicy.RUNTIME) @interface Ann { int value() default 0; }
    @Retention(RetentionPolicy.RUNTIME) @Target(ElementType.FIELD) @interface F { }
    record Point(int x, int y) { }
    record Empty() { }
    record All(byte b, short s, char c, long l, float f, double d, boolean z, String str, int[] arr, List<String> ls) { }
    record Gen<T extends Comparable<T>>(T a, @Ann(5) @F T b) implements Comparable<Gen<T>> { public int compareTo(Gen<T> o) { return a.compareTo(o.a); } static int cnt = 0; T max() { return a.compareTo(b) > 0 ? a : b; } }
    record Compact(String s, int n) { static final int MIN = 1; Compact { Objects.requireNonNull(s); if (n < MIN) n = MIN; s = s.trim(); } Compact(String s) { this(s, 0); } public String s() { return "<" + s + ">"; } }
    record Canon(int a) { Canon(int a) { this.a = a * 2; } public String toString() { return "custom"; } public boolean equals(Object o) { return o instanceof Canon; } public int hashCode() { return 3; } }
    record Var(String... xs) { record Inner(int q) { } }
    interface Shape { double area(); } private record Sq(double side) implements Shape { public double area() { return side * side; } }
    enum LocalE { A } 
    public static void main(String[] args) throws Exception {
        Point p = new Point(1, 2); System.out.println(p + " " + p.equals(new Point(1, 2)) + p.equals(null) + (p.hashCode() == new Point(1, 2).hashCode()) + p.x() + p.y); System.out.println(p.hashCode());
        System.out.println(new Empty() + "" + new Empty().equals(new Empty()) + new Empty().hashCode()); All a = new All((byte) 1, (short) 2, 'c', 4L, 0f, -0.0, true, null, null, List.of("q")); System.out.println(a + " " + a.equals(new All((byte) 1, (short) 2, 'c', 4L, -0f, -0.0, true, null, null, List.of("q"))));
        System.out.println(new Gen<>("a", "b").max() + new Gen<>(3, 2).compareTo(new Gen<>(4, 1))); System.out.println(new Compact(" t ") + new Compact("u", 9).s()); System.out.println(new Canon(4).a() + "" + new Canon(1)); System.out.println(new Var("a", "b").xs().length + "" + new Var.Inner(2)); System.out.println(new Sq(3).area());
        record Loc(int v) { int dbl() { return v * 2; } } enum E { P, Q } interface LI { int z = 4; } System.out.println(new Loc(4).dbl() + "" + E.Q + LI.z); System.out.println(Point.class.isRecord() + " " + Point.class.getRecordComponents()[1].getName() + Gen.class.getRecordComponents()[1].getAnnotations().length + Gen.class.getDeclaredField("b").getAnnotations().length + Gen.class.getDeclaredMethod("b").getAnnotations().length + Gen.class.getDeclaredConstructors()[0].getParameters()[1].getName());
    }
}
