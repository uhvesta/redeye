import java.lang.reflect.Type;

public class GenericTypeOverload {
    static class Box<T> {
        final String via;
        Box(String via) { this.via = via; }
    }

    static <N> Box<N> make(Type t) { return new Box<N>("type:" + t.getTypeName()); }
    static <N> Box<N> make(Class<N> c) { return new Box<N>("class:" + c.getName()); }
    static <N> Box<N> make(N inst) { return GenericTypeOverload.<N>make(inst.getClass()); }

    public static void main(String[] args) {
        System.out.println(make(String.class).via);
        System.out.println(make(Object.class).via);
        System.out.println(make("hi").via);
    }
}
