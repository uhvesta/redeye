import java.io.IOException;

class OverrideTyVarThrows {
    static class Base {
        void f() {}
    }

    static class Sub<E extends IOException> extends Base {
        void f() throws E {}
    }
}
