class OverloadPick {
    static String f(int x) { return "int"; }
    static String f(Object x) { return "Object"; }
    static String f(long x) { return "long"; }

    public static void main(String[] args) {
        System.out.println(f(1));
        System.out.println(f(1L));
        System.out.println(f("s"));
        System.out.println(f('c'));
        System.out.println(f(1.0));
    }
}
