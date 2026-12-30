@interface A { int value(); String s() default "x"; }
class T {
    @A int a;
    @A(value = "s") int b;
    @A(1) @A(2) int c;
    @A(value = 1, q = 2) int d;
    @Override public String toSTring() { return ""; }
}
