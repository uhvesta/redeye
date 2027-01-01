import java.io.IOException;

public class DiamondThrowsBound {
    static class DiaRteBox<T extends RuntimeException> {
        <U extends T> DiaRteBox() throws U {
        }
    }

    static class DiaIoBox<T extends IOException> {
        <U extends T> DiaIoBox() throws U {
        }
    }

    static Object makeRte() {
        return new DiaRteBox<>();
    }

    static Object makeIo() {
        try {
            return new DiaIoBox<>();
        } catch (IOException e) {
            return null;
        }
    }

    public static void main(String[] args) {
        Object r = makeRte();
        Object i = makeIo();
        System.out.println((r != null) + ":" + (i != null));
    }
}
