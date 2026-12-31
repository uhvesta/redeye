public class A {
    static String f(Object[] xs) {
        int i = 0;
        Object cur;
        do { cur = xs[i++]; } while (!(cur instanceof String s));
        return s;
    }
    public static void main(String[] args) { System.out.println(f(new Object[]{"ok"})); }
}
