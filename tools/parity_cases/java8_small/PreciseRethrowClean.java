class PreciseRethrowClean {
    static class BaseEx extends Exception {}
    static class SubEx extends BaseEx {}

    static String emptyTry() {
        try {
            int x = 1;
            return "ok:" + x;
        } catch (Exception e) {
            throw e;
        }
    }

    static String shadowedCatch() {
        try {
            throw new SubEx();
        } catch (SubEx e) {
            return "sub";
        } catch (BaseEx e) {
            throw e;
        }
    }

    static void reassignedCatch() throws BaseEx {
        try {
            throw new SubEx();
        } catch (BaseEx e) {
            e = new BaseEx();
            throw e;
        }
    }

    public static void main(String[] args) {
        String r;
        try {
            reassignedCatch();
            r = "none";
        } catch (BaseEx e) {
            r = e.getClass().getSimpleName();
        }
        System.out.println(emptyTry() + " " + shadowedCatch() + " " + r);
    }
}
