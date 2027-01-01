public class SelfBoundedCast {
    interface Lite<T extends Lite<T>> { String tag(); }

    static class Msg implements Lite<Msg> {
        final String tag;
        Msg(String tag) { this.tag = tag; }
        public String tag() { return tag; }
    }

    @SuppressWarnings("unchecked")
    static <T extends Lite<T>> T cast(Lite<?> x) { return (T) x; }
    static <T extends Lite<T>> String show(T x) { return x.tag(); }

    public static void main(String[] args) {
        Msg m = new Msg("ok");
        Msg c = cast(m);
        Object o = cast(m);
        System.out.println(show(m));
        System.out.println(c.tag());
        System.out.println(((Msg) o).tag());
        System.out.println(((Msg) cast(m)).tag());
    }
}
