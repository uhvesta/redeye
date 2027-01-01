import java.io.IOException;

public class DiamondIoThrowsUnreported {
    static class DiaIoBox<T extends IOException> {
        <U extends T> DiaIoBox() throws U {
        }
    }

    void u() {
        Object y = new DiaIoBox<>();
    }
}
