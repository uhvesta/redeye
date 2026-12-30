import java.util.*;
class T {
    static class N<X extends Number> { }
    N<String> a;
    static <C extends Comparable<C>> C m(C c) { return c; }
    void f() { m(new Object()); }
}
