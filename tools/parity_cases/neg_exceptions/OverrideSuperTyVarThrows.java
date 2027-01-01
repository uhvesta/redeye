import java.io.IOException;
import java.sql.SQLException;

class OverrideSuperTyVarThrows {
    interface I<E extends IOException> {
        void f() throws E;
    }

    static class Impl<E extends IOException> implements I<E> {
        public void f() throws SQLException {}
    }
}
