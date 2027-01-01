class ConcatOver200Dynamic {
    static String s200(int v) {
        return ""
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v;
    }

    static String s205(int v) {
        return ""
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v;
    }

    static Object o205(int v) {
        Object o = "";
        o += ""
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v + v + v + v + v + v
            + v + v + v + v + v;
        return o;
    }

    public static void main(String[] args) {
        String a = s200(1);
        String b = s205(1);
        String c = o205(1).toString();
        System.out.println(a.length() + ":" + b.length() + ":" + c.length() + ":" + b.charAt(0) + ":" + c.charAt(c.length() - 1));
    }
}
