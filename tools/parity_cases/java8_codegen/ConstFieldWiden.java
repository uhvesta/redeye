public class ConstFieldWiden {
    private final int timeout = 5;

    static long accept(long v) {
        return v;
    }

    long call() {
        return accept(this.timeout);
    }

    double callDouble() {
        return this.timeout;
    }
}
