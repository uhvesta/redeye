record Point(int x, int y) {}

class Main {
    static String describe(Object obj) {
        return switch (obj) {
            case null -> "null";
            case String s when s.length() > 3 -> {
                String upper = s.toUpperCase();
                yield "long:" + upper;
            }
            case String s -> "short:" + s;
            case Point(int x, int y) when x > 0 -> "pos(" + x + "," + y + ")";
            case Point(int x, int y) -> "pt(" + x + "," + y + ")";
            default -> "other";
        };
    }

    public static void main(String[] args) {
        System.out.println(describe(null));
        System.out.println(describe("hi"));
        System.out.println(describe("hello"));
        System.out.println(describe(new Point(3, 4)));
        System.out.println(describe(new Point(-1, 2)));
        System.out.println(describe(Integer.valueOf(99)));
    }
}
