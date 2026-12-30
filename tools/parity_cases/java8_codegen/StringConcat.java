class StringConcat {
    static String s = "f"; static Object nul = null; static String nstr = null;
    static final String CONST = "const" + 1 + 'c' + 2L + 1.5f + 2.5 + true;
    static char[] ca = {'x'};
    public String toString() { return "me"; }
    String self() { return this + "!" + this; }

    public static void main(String[] args) {
        int i = 1; long l = 2; char c = 'c'; float f = 1.0f; double d = 1e10; boolean z = false; byte b = -1; short sh = 3; Integer I = 5;
        System.out.println(i + l + "x" + i + l);
        System.out.println("" + c + i + (c + i) + (char) (c + i));
        System.out.println(s + i + l + c + f + d + z + b + sh + I + nul + nstr);
        System.out.println(CONST + CONST.length());
        System.out.println(new StringConcat().self());
        System.out.println("tag\1in\2middle" + i + "\1\2" + s);
        System.out.println(nstr + nstr);
        System.out.println("a" + ("b" + i) + ("c" + "d") + (i + 1) + null);
        System.out.println(1 + 2 + "3" + 4 + 5);
        String many = "" + i + l + c + s + i + l + c + s + i + l + c + s + i + l + c + s + i + l + c + s + i + l + c + s + i + l + c + s;
        System.out.println(many);
        System.out.println("\u00e9\ud83d\ude00\0\t\"\\" .length() + "\u4e2d" + s);
        String acc = ""; for (int k = 0; k < 3; k++) acc += k + ","; System.out.println(acc);
        System.out.println(s + new int[0].length + new String(ca) + (s == null ? "n" : s) + (i > 0));
    }
}
