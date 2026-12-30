import java.lang.annotation.*;
@Target(ElementType.METHOD) @interface M { }
@M class T {
    @FunctionalInterface interface Two { void a(); void b(); }
}
