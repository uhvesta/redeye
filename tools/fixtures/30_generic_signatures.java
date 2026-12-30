import java.lang.reflect.Method;
import java.lang.reflect.Type;
import java.lang.reflect.TypeVariable;

class Box<T extends Number> {
    T value;

    Box(T v) {
        this.value = v;
    }

    T get() {
        return this.value;
    }

    public static <U> U identity(U x) {
        return x;
    }
}

class IntBox extends Box<Integer> {
    IntBox(Integer v) {
        super(v);
    }
}

class Main {
    public static void main(String[] args) throws Exception {
        Box<Integer> b = new IntBox(42);
        System.out.println("val=" + b.get());
        System.out.println("id=" + Box.identity("ok"));

        TypeVariable<?>[] tps = Box.class.getTypeParameters();
        System.out.println("tp.len=" + tps.length + " tp0=" + tps[0].getName());
        Type[] bounds = tps[0].getBounds();
        System.out.println("bound0=" + bounds[0].getTypeName());

        Type gsup = IntBox.class.getGenericSuperclass();
        System.out.println("gsup=" + gsup.getTypeName());
    }
}
