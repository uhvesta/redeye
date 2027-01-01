import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;
import java.lang.reflect.Constructor;
import java.lang.reflect.RecordComponent;
import java.util.Objects;

class RecordCompactAnnotated {
    @Retention(RetentionPolicy.RUNTIME)
    @Target(ElementType.RECORD_COMPONENT)
    @interface CompAnn {
        String value();
    }

    @Retention(RetentionPolicy.RUNTIME)
    @Target(ElementType.FIELD)
    @interface FieldAnn {
        int value();
    }

    @Retention(RetentionPolicy.RUNTIME)
    @Target(ElementType.METHOD)
    @interface MethodAnn {
    }

    @Retention(RetentionPolicy.RUNTIME)
    @Target(ElementType.PARAMETER)
    @interface ParamAnn {
    }

    @Retention(RetentionPolicy.RUNTIME)
    @Target(ElementType.TYPE_USE)
    @interface TypeUseAnn {
        int value();
    }

    @Retention(RetentionPolicy.RUNTIME)
    @Target(ElementType.CONSTRUCTOR)
    @interface CtorAnn {
    }

    @Retention(RetentionPolicy.CLASS)
    @Target(ElementType.RECORD_COMPONENT)
    @interface ClassOnlyCompAnn {
    }

    @Retention(RetentionPolicy.RUNTIME)
    @Target({
        ElementType.RECORD_COMPONENT,
        ElementType.FIELD,
        ElementType.METHOD,
        ElementType.PARAMETER
    })
    @interface AllFour {
        String value();
    }

    record Entry(
        @CompAnn("label")
        @FieldAnn(7)
        @MethodAnn
        @ParamAnn
        @TypeUseAnn(1)
        @ClassOnlyCompAnn
        @AllFour("a")
        String name,
        @CompAnn("score")
        @TypeUseAnn(2)
        int score
    ) {
        @CtorAnn
        Entry {
            Objects.requireNonNull(name);
            name = name.trim();
            if (score < 0) {
                score = 0;
            }
            if (score > 100) {
                score = 100;
            }
        }

        Entry(String name) {
            this(name, 50);
        }
    }

    record Tagged<T>(@TypeUseAnn(3) @AllFour("t") T value, @FieldAnn(9) int rank) {
        Tagged {
            Objects.requireNonNull(value);
            if (rank < 0) {
                rank = 0;
            }
        }
    }

    public static void main(String[] args) throws Exception {
        Entry e = new Entry("  ok  ", 150);
        Entry d = new Entry("  hi ");
        Tagged<String> t = new Tagged<>("v", -3);
        System.out.println(e + " " + d + " " + t);

        RecordComponent rc0 = Entry.class.getRecordComponents()[0];
        Constructor<?> cc = Entry.class.getDeclaredConstructor(String.class, int.class);
        System.out.println(
            rc0.getAnnotations().length + " "
                + rc0.getAnnotatedType().getAnnotations().length + " "
                + Entry.class.getDeclaredField("name").getAnnotations().length + " "
                + Entry.class.getDeclaredMethod("name").getAnnotations().length + " "
                + cc.getAnnotations().length + " "
                + cc.getParameterAnnotations()[0].length + " "
                + cc.getAnnotatedParameterTypes()[0].getAnnotations().length
        );
    }
}
