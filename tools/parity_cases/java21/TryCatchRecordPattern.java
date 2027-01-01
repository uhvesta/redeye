class TryCatchRecordPattern {
    record Box(Object v) { }
    record Bad(int x) {
        public int x() {
            throw new RuntimeException("boom");
        }
    }
    record Res(String name) implements AutoCloseable {
        @Override public void close() { }
    }

    static String handle(Object o) {
        try (Res r = new Res("r")) {
            if (o instanceof Integer) {
                throw new IllegalArgumentException(r.name());
            }
            return "ok";
        } catch (IllegalArgumentException e) {
            Object target = o instanceof Box ? o : new Box(e.getMessage());
            return switch (target) {
                case Box(String s) -> "catch-s:" + s;
                case Box(Integer i) -> "catch-i:" + i;
                default -> "catch-other";
            };
        }
    }

    static String handleMatchException() {
        try {
            try (Res r = new Res("r2")) {
                throw new IllegalStateException(r.name());
            } catch (IllegalStateException e) {
                Bad b = new Bad(1);
                return switch (b) {
                    case Bad(int x) -> "x:" + x;
                };
            }
        } catch (MatchException me) {
            return "wrapped:" + me.getCause().getClass().getSimpleName();
        }
    }

    public static void main(String[] args) {
        System.out.println(handle("a") + " " + handle(1) + " " + handleMatchException());
    }
}
