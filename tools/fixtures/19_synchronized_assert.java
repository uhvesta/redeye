class Counter {
    final Object lock = new Object();
    int value = 0;

    int addAndGet(int delta) {
        synchronized (lock) {
            value += delta;
            return value;
        }
    }

    void riskyAdd(int delta) {
        synchronized (lock) {
            value += delta;
            if (delta < 0) {
                throw new IllegalArgumentException("neg:" + delta);
            }
        }
    }
}

class Main {
    static int checkPositive(int x) {
        assert x > 0 : "must be positive";
        assert true;
        return x * 2;
    }

    public static void main(String[] args) {
        Counter c = new Counter();
        System.out.println("a1=" + c.addAndGet(5));
        System.out.println("a2=" + c.addAndGet(7));
        try {
            c.riskyAdd(-2);
        } catch (IllegalArgumentException e) {
            System.out.println("ex=" + e.getMessage());
        }
        // Re-acquire lock to confirm monitorexit ran on exception path
        System.out.println("a3=" + c.addAndGet(3));
        System.out.println("chk=" + checkPositive(21));
    }
}
