class Main {
    static String classify(int x) {
        try {
            if (x == 1) {
                throw new IllegalArgumentException("bad-arg");
            }
            if (x == 2) {
                throw new IllegalStateException("bad-state");
            }
            return "ok:" + x;
        } catch (IllegalArgumentException | IllegalStateException e) {
            return "multi:" + e.getMessage();
        }
    }

    public static void main(String[] args) {
        System.out.println(classify(0));
        System.out.println(classify(1));
        System.out.println(classify(2));

        // do-while executes at least once even when condition is false
        int once = 0;
        do {
            once++;
        } while (false);
        System.out.println("once=" + once);

        // do-while with continue and break
        int i = 0;
        int sum = 0;
        do {
            i++;
            if (i == 3) {
                continue;
            }
            if (i == 6) {
                break;
            }
            sum += i;
        } while (i < 10);
        System.out.println("dowhile=" + sum + ",i=" + i);
    }
}
