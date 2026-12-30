import java.lang.annotation.*;
import java.util.*;

class TypeAnnotations {
    @Retention(RetentionPolicy.RUNTIME) @Target(ElementType.TYPE_USE) @interface NonNull { int value() default 0; }
    @Retention(RetentionPolicy.RUNTIME) @Target(ElementType.TYPE_PARAMETER) @interface P {}

    static class Holder<@P T extends @NonNull(1) Object> extends @NonNull(2) ArrayList<@NonNull(3) T> implements @NonNull(4) Cloneable {
        @NonNull(5) String f;
        List<@NonNull(6) ? extends @NonNull(7) Number> g;
        @NonNull(8) int @NonNull(9) [] @NonNull(10) [] arr;
        <@P U> @NonNull(11) String m(@NonNull(12) String a, List<@NonNull(13) String> b) throws @NonNull(14) Exception {
            @NonNull(15) String local = (@NonNull(16) String) a;
            Object o = new @NonNull(17) Object();
            if (o instanceof @NonNull(18) String) return "";
            return local;
        }
    }

    public static void main(String[] args) throws Exception {
        System.out.println(Holder.class.getAnnotatedSuperclass().getAnnotations().length);
        System.out.println(Holder.class.getDeclaredField("f").getAnnotatedType().getAnnotation(NonNull.class).value());
        System.out.println(Holder.class.getDeclaredMethod("m", String.class, List.class).getAnnotatedReturnType().getAnnotation(NonNull.class).value());
        System.out.println(Holder.class.getTypeParameters()[0].getAnnotations().length);
    }
}
