public class OutsideHeadSpot {
    static final class Box<U> {
        private final U value;

        Box(U value) {
            this.value = value;
        }

        Box<U> step() {
            return this;
        }

        U orElse(U other) {
            return value != null ? value : other;
        }
    }

    static Box<Boolean> box(Boolean value) {
        return new Box<Boolean>(value);
    }

    static final class Chain {
        private final Boolean tail;

        Chain(Boolean tail) {
            this.tail = tail;
        }

        Chain next() {
            return this;
        }

        Boolean flag() {
            return tail;
        }
    }

    static int directGeneric(Boolean val, boolean fallback) {
        if (
            box(val)
                .step()
                .orElse(fallback)
        ) {
            return 1;
        }
        return 0;
    }

    static int rhsNestedGeneric(boolean ok, Boolean val, boolean fallback) {
        if (ok
            &&
            (
                (
                    box(val)
                        .step()
                        .orElse(fallback)
                )
            )
        ) {
            return 1;
        }
        return 0;
    }

    static int directNestedBool(Boolean b) {
        if (
            (
                (
                    b
                )
            )
        ) {
            return 1;
        }
        return 0;
    }

    static int rhsGeneric(boolean ok, Boolean val, boolean fallback) {
        if (ok
            && box(val)
                .step()
                .orElse(fallback)) {
            return 1;
        }
        return 0;
    }

    static int rhsNonGeneric(boolean ok, Chain c) {
        if (ok
            && c
                .next()
                .flag()) {
            return 1;
        }
        return 0;
    }

    public static void main(String[] args) {
        System.out.println(directGeneric(Boolean.FALSE, true));
        System.out.println(directGeneric(Boolean.TRUE, false));
        System.out.println(directGeneric(null, false));
        System.out.println(directGeneric(null, true));
        System.out.println(rhsNestedGeneric(false, Boolean.TRUE, true));
        System.out.println(rhsNestedGeneric(true, Boolean.FALSE, true));
        System.out.println(rhsNestedGeneric(true, Boolean.TRUE, false));
        System.out.println(rhsNestedGeneric(true, null, true));
        System.out.println(directNestedBool(Boolean.FALSE));
        System.out.println(directNestedBool(Boolean.TRUE));
        System.out.println(rhsGeneric(false, Boolean.TRUE, true));
        System.out.println(rhsGeneric(true, Boolean.FALSE, true));
        System.out.println(rhsGeneric(true, Boolean.TRUE, false));
        System.out.println(rhsGeneric(true, null, true));
        System.out.println(rhsNonGeneric(false, null));
        System.out.println(rhsNonGeneric(true, new Chain(Boolean.FALSE)));
        System.out.println(rhsNonGeneric(true, new Chain(Boolean.TRUE)));
    }
}
