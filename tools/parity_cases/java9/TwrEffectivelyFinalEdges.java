import java.util.ArrayList;
import java.util.List;

class TwrEffectivelyFinalEdges {
    static final class Res implements AutoCloseable {
        final String name;
        final List<String> log;
        final boolean failOnClose;

        Res(String name, List<String> log, boolean failOnClose) {
            this.name = name;
            this.log = log;
            this.failOnClose = failOnClose;
        }

        public void close() {
            log.add("close:" + name);
            if (failOnClose) {
                throw new IllegalStateException("close-err:" + name);
            }
        }
    }

    static final List<String> STATIC_LOG = new ArrayList<String>();
    static final Res STATIC_RES = new Res("static", STATIC_LOG, false);
    final Res outerField;

    TwrEffectivelyFinalEdges(List<String> log) {
        this.outerField = new Res("outer", log, false);
    }

    final class Inner {
        void run() {
            try (outerField; TwrEffectivelyFinalEdges.this.outerField; STATIC_RES) {
                outerField.log.add("inner");
            }
        }
    }

    static String earlyReturn(boolean flag, List<String> log) {
        Res chosen;
        if (flag) {
            chosen = new Res("T", log, false);
        } else {
            chosen = new Res("F", log, false);
        }
        try (chosen; Res inner = new Res("I", log, false)) {
            if (flag) {
                log.add("ret-T");
                return chosen.name + "+" + inner.name;
            }
            log.add("ret-F");
        }
        return chosen.name;
    }

    static String nestedAndSuppressed(List<String> log) {
        Res a = new Res("a", log, true);
        Res b = new Res("b", log, true);
        try (a; b) {
            log.add("body");
            throw new IllegalArgumentException("body-err");
        } catch (IllegalArgumentException e) {
            Throwable[] sup = e.getSuppressed();
            return e.getMessage() + ":" + sup.length + ":" + sup[0].getMessage() + ":" + sup[1].getMessage() + ":" + a.name + ":" + b.name;
        }
    }

    static String nestedEarlyReturn(List<String> log) {
        Res outer = new Res("o", log, false);
        try (outer) {
            Res mid = new Res("m", log, false);
            try (mid) {
                log.add("nested");
                return outer.name + mid.name;
            }
        }
    }

    public static void main(String[] args) {
        STATIC_LOG.clear();
        List<String> log1 = new ArrayList<String>();
        System.out.println(earlyReturn(true, log1) + " " + log1);
        List<String> log2 = new ArrayList<String>();
        System.out.println(earlyReturn(false, log2) + " " + log2);
        List<String> log3 = new ArrayList<String>();
        System.out.println(nestedAndSuppressed(log3) + " " + log3);
        List<String> log4 = new ArrayList<String>();
        System.out.println(nestedEarlyReturn(log4) + " " + log4);
        List<String> log5 = new ArrayList<String>();
        new TwrEffectivelyFinalEdges(log5).new Inner().run();
        System.out.println(log5 + " " + STATIC_LOG);
    }
}
