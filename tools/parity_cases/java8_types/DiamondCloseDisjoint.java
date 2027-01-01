import java.io.FileNotFoundException;
import java.io.IOException;
import java.sql.SQLException;

class DiamondCloseDisjoint {
    interface CloseIO extends AutoCloseable {
        @Override void close() throws IOException;
    }

    interface CloseSQL extends AutoCloseable {
        @Override void close() throws SQLException;
    }

    interface CloseBoth extends CloseIO, CloseSQL { }

    interface CloseA extends AutoCloseable {
        @Override void close() throws FileNotFoundException, SQLException;
    }

    interface CloseB extends AutoCloseable {
        @Override void close() throws IOException, ClassNotFoundException;
    }

    interface CloseOverlap extends CloseA, CloseB { }

    static String useDisjoint(CloseBoth r) {
        try (CloseBoth x = r) {
            return "disjoint";
        }
    }

    static String useOverlap(CloseOverlap r) throws FileNotFoundException {
        try (CloseOverlap x = r) {
            return "overlap";
        }
    }

    public static void main(String[] args) throws FileNotFoundException {
        System.out.println(useDisjoint(() -> { }) + " " + useOverlap(() -> { }));
    }
}
