class Main {
    static int sideEffects = 0;

    static boolean bump(boolean ret) {
        sideEffects++;
        return ret;
    }

    public static void main(String[] args) {
        int sum = 0;
        for (int i = 0; i < 10; i++) {
            if (i % 2 == 0) {
                continue;
            }
            if (i == 9) {
                break;
            }
            sum += i;
        }
        System.out.println("for:" + sum);

        int w = 5;
        int fact = 1;
        while (w > 1) {
            fact *= w;
            w--;
        }
        System.out.println("while:" + fact);

        int tern = (sum > 10) ? 100 : 200;
        System.out.println("tern:" + tern);

        boolean a = false && bump(true);
        boolean b = true || bump(false);
        boolean c = true && bump(true);
        System.out.println("sc:" + a + "," + b + "," + c + ",se=" + sideEffects);
    }
}
