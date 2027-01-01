import java.io.IOException;
import java.sql.SQLException;

class DiamondCloseNeverThrown {
    interface CloseIO extends AutoCloseable {
        @Override void close() throws IOException;
    }

    interface CloseSQL extends AutoCloseable {
        @Override void close() throws SQLException;
    }

    interface CloseBoth extends CloseIO, CloseSQL { }

    void f(CloseBoth r) {
        try (CloseBoth x = r) {
        } catch (IOException e) {
        }
    }
}
