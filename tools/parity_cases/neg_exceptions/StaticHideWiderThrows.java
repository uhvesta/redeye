import java.io.IOException;

class StaticHideWiderThrows {
    static class Base {
        static void f() {}
    }

    static class Sub extends Base {
        static void f() throws IOException {}
    }
}
