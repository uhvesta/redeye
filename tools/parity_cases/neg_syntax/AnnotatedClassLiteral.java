import java.lang.annotation.ElementType;
import java.lang.annotation.Target;

class AnnotatedClassLiteral {
    @Target(ElementType.TYPE_USE)
    @interface A {}

    static class Outer {
        static class Inner {}
    }

    Class<?> c = Outer.@A Inner.class;
}
