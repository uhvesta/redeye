class StaticInInner {
    class In { static int n = 3; static String s() { return "s" + n; } record R(int a) { } interface J { } enum E { X } }
    public static void main(String[] args) { In.n++; System.out.println(In.s() + new In.R(2) + In.E.X); class L { static int c = 7; } System.out.println(L.c); }
}
