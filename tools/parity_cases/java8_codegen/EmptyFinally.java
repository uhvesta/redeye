public class EmptyFinally {
    boolean flag() {
        return true;
    }

    void whileTryEmptyFinally() {
        Object o = null;
        while (flag()) {
            try {
                if (o == null) {
                    o = new Object();
                }
            } finally {
            }
        }
    }

    void tryCatchEmptyFinally() {
        try {
            flag();
        } catch (RuntimeException e) {
            flag();
        } finally {
            // empty
        }
    }
}
