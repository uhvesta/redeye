import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;
import java.util.function.Supplier;

class QualifiedAnnotatedMref {
    @Retention(RetentionPolicy.RUNTIME)
    @Target(ElementType.TYPE_USE)
    @interface A {}

    static class Outer {
        static class Inner {
            int v = 7;
        }

        class Sub {
            int w = 9;
        }

        int makeSub() {
            Supplier<Outer.@A Sub> s = Outer.@A Sub::new;
            return s.get().w;
        }
    }

    public static void main(String[] args) {
        Supplier<Outer.@A Inner> s = Outer.@A Inner::new;
        Outer.@A Inner inner = s.get();
        Outer outer = new Outer();
        System.out.println(inner.v + " " + outer.makeSub());
    }
}
