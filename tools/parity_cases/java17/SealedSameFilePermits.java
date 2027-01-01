import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;
import java.util.Arrays;

@Retention(RetentionPolicy.RUNTIME)
@Target(ElementType.TYPE_USE)
@interface PermitTag {
    int permits() default 0;
}

sealed abstract class Base permits Leaf, Mid {
    abstract int value();
}

final class Leaf extends Base {
    int value() {
        return 1;
    }
}

sealed abstract class Mid extends @PermitTag(permits = 1) Base permits MidLeaf {
}

final class MidLeaf extends Mid {
    int value() {
        return 2;
    }
}

sealed interface TopI {
    int id();
}

record TopRec(int id) implements TopI {
}

non-sealed class TopNonSealed implements TopI {
    public int id() {
        return 4;
    }
}

class TopSub extends TopNonSealed {
    public int id() {
        return 5;
    }
}

class SealedSameFilePermits {
    static String names(Class<?> c, boolean sort) {
        Class<?>[] ps = c.getPermittedSubclasses();
        String[] ns = new String[ps.length];
        for (int i = 0; i < ps.length; i++) {
            ns[i] = ps[i].getSimpleName();
        }
        if (sort) {
            Arrays.sort(ns);
        }
        return Arrays.toString(ns);
    }

    public static void main(String[] args) {
        Base a = new Leaf();
        Base b = new MidLeaf();
        TopI c = new TopRec(3);
        TopI d = new TopNonSealed();
        TopI e = new TopSub();
        PermitTag tag = Mid.class.getAnnotatedSuperclass().getAnnotation(PermitTag.class);
        System.out.println(a.value() + b.value() + c.id() + d.id() + e.id());
        System.out.println(Base.class.isSealed() + " " + names(Base.class, false));
        System.out.println(Mid.class.isSealed() + " " + names(Mid.class, false) + " " + tag.permits());
        System.out.println(TopI.class.isSealed() + " " + names(TopI.class, true));
        System.out.println(TopNonSealed.class.isSealed() + " " + TopSub.class.isSealed());
    }
}
