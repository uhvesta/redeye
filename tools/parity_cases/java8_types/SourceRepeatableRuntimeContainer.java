import java.lang.annotation.Repeatable;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;

class SourceRepeatableRuntimeContainer {
    @Retention(RetentionPolicy.SOURCE)
    @Repeatable(Container.class)
    @interface SrcTag {
        String value();
    }

    @Retention(RetentionPolicy.RUNTIME)
    @interface Container {
        SrcTag[] value();
    }

    @SrcTag("single")
    static class Single { }

    @SrcTag("one")
    @SrcTag("two")
    static class Repeated { }

    @Retention(RetentionPolicy.SOURCE)
    @Repeatable(ClassContainer.class)
    @interface SrcClassTag {
        String value();
    }

    @Retention(RetentionPolicy.CLASS)
    @interface ClassContainer {
        SrcClassTag[] value();
    }

    @SrcClassTag("a")
    @SrcClassTag("b")
    static class RepeatedClass { }

    public static void main(String[] args) {
        Container single = Single.class.getAnnotation(Container.class);
        Container rep = Repeated.class.getAnnotation(Container.class);
        System.out.println((single == null) + " " + (rep != null) + " " + Single.class.getAnnotations().length + " " + Repeated.class.getAnnotations().length);
    }
}
