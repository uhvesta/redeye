class Logger {
    String tag;

    Logger(String tag) {
        this.tag = tag;
    }

    String format(String... items) {
        StringBuilder sb = new StringBuilder();
        sb.append(tag).append("[");
        for (int i = 0; i < items.length; i++) {
            if (i > 0) {
                sb.append(",");
            }
            sb.append(items[i]);
        }
        sb.append("]");
        return sb.toString();
    }
}

class Main {
    static int sum(int... nums) {
        int s = 0;
        for (int n : nums) {
            s += n;
        }
        return s;
    }

    static String join(String sep, String... parts) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < parts.length; i++) {
            if (i > 0) {
                sb.append(sep);
            }
            sb.append(parts[i]);
        }
        return sb.toString();
    }

    public static void main(String[] args) {
        System.out.println("sum0=" + sum());
        System.out.println("sum1=" + sum(42));
        System.out.println("sum4=" + sum(1, 2, 3, 4));
        System.out.println("j0=" + join("-"));
        System.out.println("j3=" + join("-", "a", "b", "c"));
        String[] arr = new String[] { "x", "y" };
        System.out.println("jArr=" + join(":", arr));
        Logger lg = new Logger("LOG");
        System.out.println(lg.format("one", "two"));
        System.out.println(lg.format());
    }
}
