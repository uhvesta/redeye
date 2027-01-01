class EmptyFinallyEdges {
    static int returnInside(int x) {
        try {
            if (x == 0) {
                return 10;
            }
            return 20;
        } finally {
        }
    }

    static int throwInside(boolean fail) {
        try {
            try {
                if (fail) {
                    throw new IllegalStateException("boom");
                }
                return 1;
            } finally {
            }
        } catch (IllegalStateException e) {
            return 2;
        }
    }

    static int nestedLoop(int n) {
        int s = 0;
        for (int i = 0; i < n; i++) {
            try {
                try {
                    if (i == 2) {
                        continue;
                    }
                    if (i == 4) {
                        break;
                    }
                    s += i;
                } finally {
                }
            } finally {
            }
        }
        return s;
    }

    static int switchInTry(int x) {
        try {
            switch (x) {
                case 0: return 100;
                case 1: break;
                default: return 300;
            }
        } finally {
        }
        return 200;
    }

    static class Res implements AutoCloseable {
        final StringBuilder log;
        Res(StringBuilder log) { this.log = log; }
        public void close() { log.append('C'); }
    }

    static String twrEmptyFinally() {
        StringBuilder log = new StringBuilder();
        try (Res r = new Res(log)) {
            log.append('B');
        } finally {
        }
        return log.toString();
    }

    public static void main(String[] args) {
        System.out.println(
            returnInside(0) + " "
            + returnInside(1) + " "
            + throwInside(false) + " "
            + throwInside(true) + " "
            + nestedLoop(6) + " "
            + switchInTry(0) + " "
            + switchInTry(1) + " "
            + switchInTry(9) + " "
            + twrEmptyFinally()
        );
    }
}
