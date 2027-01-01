class ConcatNullSideEffect {
    static int count;

    static boolean bump() {
        count++;
        return true;
    }

    static String left() {
        return (bump() ? null : null) + "x";
    }

    static String middle() {
        return "a" + (bump() ? null : null) + "b";
    }

    static String right(String s) {
        return s + (bump() ? null : null);
    }

    public static void main(String[] args) {
        System.out.println(left() + ":" + middle() + ":" + right("z") + ":" + count);
    }
}
