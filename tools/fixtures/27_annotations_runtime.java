import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;

@Retention(RetentionPolicy.RUNTIME)
@interface Tag {
    String value() default "hi";
    int num() default 7;
}

@Tag(value = "custom", num = 42)
class TaggedCustom {
}

@Tag
class TaggedDefault {
}

class Main {
    public static void main(String[] args) {
        Tag t1 = TaggedCustom.class.getAnnotation(Tag.class);
        System.out.println("custom:" + t1.value() + ":" + t1.num());

        Tag t2 = TaggedDefault.class.getAnnotation(Tag.class);
        System.out.println("default:" + t2.value() + ":" + t2.num());
    }
}
