class StaticNested {
    static int cnt = 0; int id = ++cnt; static StaticNested self = new StaticNested(); StaticNested other;
    StaticNested chain(int n) { other = new StaticNested(); return other; }
    static String over(StaticNested s) { return "S"; } static String over(Object s) { return "O"; }
    int fib(int n) { return n < 2 ? n : fib(n - 1) + this.fib(n - 2); }
    void varargs(String f, int... r) { System.out.println(String.format(f, r.length)); }
    strictfp double sf(double d) { return d * 3; } native void nat(); transient int tr = 1; volatile long vo = 2;
    public static void main(String... args) {
        self.chain(1).chain(2).id += 5; System.out.println(cnt + " " + self.other.other.id); System.out.println(over(self) + over((Object) self) + over(null)); self.varargs("%d", 1, 2); self.varargs("%d");
        System.out.println(self.fib(12)); self.tr++; self.vo += self.tr; System.out.println(self.vo); StaticNested nul = null; System.out.println(nul.cnt + nul.over(null)); System.out.println(self.sf(1.5)); ; ;
        System.out.printf("%s %d%n", "p", 3); System.out.println(String.join("-", "a", "b")); int $ = 1, _x = 2, été = 3; System.out.println($ + _x + été); \u0053ystem.out.println("uni");
    }
}
