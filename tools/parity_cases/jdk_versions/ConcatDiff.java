class ConcatDiff {
    static String two(String a, int b) {
        return a + ":" + b;
    }

    static String many(String a, String b, String c, Object o, long l, double d, boolean z, char ch) {
        return "p" + a + b + c + o + l + d + z + ch + "s";
    }

    static String nullLit(String a) {
        return a + null;
    }

    static String withSpecialChars(String a) {
        return a + "\u0001" + "\u0002" + "x";
    }

    static String leadInt(int x, String s) {
        return x + s;
    }

    static String objOnly(Object o) {
        return "" + o;
    }

    public static void main(String[] args) {
        System.out.println(two("a", 1));
        System.out.println(many("1", "2", "3", "4", 5L, 6.0, true, 'c'));
        System.out.println(nullLit("x"));
        System.out.println(withSpecialChars("q").length());
        System.out.println(leadInt(7, "y"));
        System.out.println(objOnly(null));
    }
}
