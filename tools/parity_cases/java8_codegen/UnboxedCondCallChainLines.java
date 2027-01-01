import java.util.Optional;

public class UnboxedCondCallChainLines {
    static final class Chain {
        private int remaining;
        private final Boolean tail;

        Chain(int remaining, Boolean tail) {
            this.remaining = remaining;
            this.tail = tail;
        }

        Chain next() {
            return this;
        }

        Boolean flag() {
            if (remaining > 0) {
                remaining--;
                return Boolean.TRUE;
            }
            return tail;
        }
    }

    static boolean returnAndOptional(boolean ok, Boolean flag) {
        return ok && Optional.ofNullable(flag)
            .orElse(false);
    }

    static boolean returnAndOptionalSameLine(boolean ok, Boolean flag) {
        return ok && Optional.ofNullable(flag).orElse(false);
    }

    static int ifAndChain(boolean ok, Chain c) {
        if (ok
            && c
                .next()
                .flag()) {
            return 1;
        }
        return 0;
    }

    static int whileAndChain(boolean ok, Chain c) {
        int n = 0;
        while (ok
            && c
                .next()
                .flag()) {
            n++;
        }
        return n;
    }

    static int ifOrChain(boolean ok, Chain c) {
        if (ok
            || c
                .next()
                .flag()) {
            return 1;
        }
        return 0;
    }

    static int whileOrChain(boolean ok, Chain c) {
        int n = 0;
        while (!ok
            || c
                .next()
                .flag()) {
            n++;
            if (n > 3) {
                break;
            }
        }
        return n;
    }

    static int ifDirectChain(Chain c) {
        if (c
            .next()
            .flag()) {
            return 1;
        }
        return 0;
    }

    static int whileDirectChain(Chain c) {
        int n = 0;
        while (c
            .next()
            .flag()) {
            n++;
        }
        return n;
    }

    public static void main(String[] args) {
        System.out.println(returnAndOptional(false, Boolean.TRUE));
        System.out.println(returnAndOptional(true, null));
        System.out.println(returnAndOptional(true, Boolean.TRUE));
        System.out.println(returnAndOptionalSameLine(true, Boolean.FALSE));
        System.out.println(returnAndOptionalSameLine(true, Boolean.TRUE));
        System.out.println(ifAndChain(false, new Chain(1, Boolean.TRUE)));
        System.out.println(ifAndChain(true, new Chain(0, Boolean.FALSE)));
        System.out.println(ifAndChain(true, new Chain(1, Boolean.FALSE)));
        System.out.println(whileAndChain(true, new Chain(2, Boolean.FALSE)));
        System.out.println(ifOrChain(true, new Chain(0, Boolean.FALSE)));
        System.out.println(ifOrChain(false, new Chain(0, Boolean.FALSE)));
        System.out.println(ifOrChain(false, new Chain(1, Boolean.FALSE)));
        System.out.println(whileOrChain(true, new Chain(2, Boolean.FALSE)));
        System.out.println(ifDirectChain(new Chain(0, Boolean.FALSE)));
        System.out.println(ifDirectChain(new Chain(0, Boolean.TRUE)));
        System.out.println(whileDirectChain(new Chain(2, Boolean.FALSE)));
    }
}
