import java.lang.annotation.*;
import java.util.*;

class Annotations {
    enum Level { LOW, HIGH }
    @Retention(RetentionPolicy.RUNTIME) @interface Sub { int value() default 3; }
    @Retention(RetentionPolicy.RUNTIME) @Repeatable(Tags.class) @interface Tag { String value(); }
    @Retention(RetentionPolicy.RUNTIME) @interface Tags { Tag[] value(); }
    @Retention(RetentionPolicy.RUNTIME) @Target({ElementType.TYPE, ElementType.METHOD, ElementType.FIELD, ElementType.PARAMETER, ElementType.CONSTRUCTOR})
    @interface Full {
        byte b() default 1; short s() default -2; int i() default 1 << 4; long l() default 5L; char c() default 'x';
        float f() default 1.5f; double d() default 2.5; boolean z() default true; String str() default "a" + "b";
        Class<?> k() default Map.Entry.class; Level e() default Level.HIGH; Sub sub() default @Sub(9);
        int[] ints() default {1, 2}; String[] none() default {}; Class<?>[] ks() default {int.class, String[].class}; Sub[] subs() default {@Sub, @Sub(1)};
    }
    @Retention(RetentionPolicy.CLASS) @interface Invisible {}
    @Retention(RetentionPolicy.SOURCE) @interface Gone {}

    static final int K = 7;

    @Tag("one") @Tag("two") @Full(i = K + 1, ints = 5, str = "q", k = void.class) @Invisible @Gone
    static class Target1 {
        @Full(none = {"x", "y"}) @Deprecated int field;
        @Full Target1(@Full(c = '\n') int p, String q) {}
        @Tag("single") void m(@Invisible int a, @Full(z = false) String b) {}
    }

    public static void main(String[] args) throws Exception {
        for (Tag t : Target1.class.getAnnotationsByType(Tag.class)) System.out.println(t.value());
        Full f = Target1.class.getAnnotation(Full.class);
        System.out.println(f.b() + " " + f.s() + " " + f.i() + " " + f.l() + " " + f.c() + " " + f.f() + " " + f.d() + " " + f.z() + " " + f.str());
        System.out.println(f.k() + " " + f.e() + " " + f.sub().value() + " " + Arrays.toString(f.ints()) + f.none().length + Arrays.toString(f.ks()) + f.subs()[0].value() + f.subs()[1].value());
        System.out.println(Target1.class.getDeclaredField("field").getAnnotations().length);
        System.out.println((int) ((Full) Target1.class.getDeclaredMethod("m", int.class, String.class).getParameterAnnotations()[1][0]).c());
        System.out.println(Target1.class.getDeclaredConstructors()[0].getParameterAnnotations()[0].length);
    }
}
