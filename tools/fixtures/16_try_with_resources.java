class Res implements AutoCloseable {
    final String name;
    final boolean failClose;
    final StringBuilder log;

    Res(String name, boolean failClose, StringBuilder log) {
        this.name = name;
        this.failClose = failClose;
        this.log = log;
        log.append("open:").append(name).append(";");
    }

    public void close() {
        log.append("close:").append(name).append(";");
        if (failClose) {
            throw new IllegalStateException("closeFail:" + name);
        }
    }
}

class Main {
    public static void main(String[] args) {
        // 1. Normal LIFO close order
        StringBuilder log1 = new StringBuilder();
        try (Res r1 = new Res("A", false, log1); Res r2 = new Res("B", false, log1)) {
            log1.append("body;");
        }
        System.out.println("t1=" + log1.toString());

        // 2. Body throws, close succeeds
        StringBuilder log2 = new StringBuilder();
        try {
            try (Res r1 = new Res("C", false, log2)) {
                log2.append("work;");
                throw new IllegalArgumentException("bodyErr");
            }
        } catch (IllegalArgumentException e) {
            log2.append("caught:").append(e.getMessage()).append(";sup=").append(e.getSuppressed().length);
        }
        System.out.println("t2=" + log2.toString());

        // 3. Body throws AND close throws -> suppressed exception attached
        StringBuilder log3 = new StringBuilder();
        try {
            try (Res r1 = new Res("D", true, log3)) {
                throw new IllegalArgumentException("primary");
            }
        } catch (IllegalArgumentException e) {
            Throwable[] sups = e.getSuppressed();
            log3.append("caught:").append(e.getMessage())
                .append(";supCount=").append(sups.length)
                .append(";sup0=").append(sups[0].getMessage());
        }
        System.out.println("t3=" + log3.toString());

        // 4. Null resource is safely skipped
        StringBuilder log4 = new StringBuilder();
        try (Res r = null) {
            log4.append("nullOk");
        }
        System.out.println("t4=" + log4.toString());
    }
}
