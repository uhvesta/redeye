class StaticField {
    static int a = 3;
    static String s = "x";
    static final long L = 5L;

    public static void main(String[] args) {
        a += 4;
        System.out.println(a);
        System.out.println(s);
        System.out.println(L);
    }
}
