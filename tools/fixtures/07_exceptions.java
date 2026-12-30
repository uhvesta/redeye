class CheckedBoom extends Exception {
    CheckedBoom(String msg) {
        super(msg);
    }
}

class Main {
    static int risky(int x) throws CheckedBoom {
        if (x < 0) {
            throw new CheckedBoom("neg:" + x);
        }
        if (x == 0) {
            throw new IllegalArgumentException("zero");
        }
        return x * 2;
    }

    public static void main(String[] args) {
        int[] inputs = new int[] { 5, 0, -3 };
        for (int v : inputs) {
            StringBuilder log = new StringBuilder();
            try {
                log.append("ok=").append(risky(v));
            } catch (CheckedBoom e) {
                log.append("checked=").append(e.getMessage());
            } catch (RuntimeException e) {
                log.append("runtime=").append(e.getMessage());
            } finally {
                log.append(":fin");
            }
            System.out.println(log.toString());
        }
    }
}
