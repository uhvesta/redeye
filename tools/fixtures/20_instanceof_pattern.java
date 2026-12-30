class Main {
    static String describe(Object obj) {
        if (obj instanceof String s && s.length() > 3) {
            return "longStr:" + s.toUpperCase() + ":" + s.length();
        } else if (obj instanceof String s) {
            return "shortStr:" + s;
        } else if (obj instanceof Integer n) {
            return "int:" + (n.intValue() * 10);
        }
        return "other";
    }

    static String quick(Object obj) {
        return (obj instanceof String s) ? ("S=" + s.length()) : "N";
    }

    public static void main(String[] args) {
        System.out.println(describe("hello"));
        System.out.println(describe("hi"));
        System.out.println(describe(Integer.valueOf(7)));
        System.out.println(describe(null));
        System.out.println(quick("world") + "," + quick(Integer.valueOf(1)));
    }
}
