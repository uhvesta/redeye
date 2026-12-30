class Main {
    public static void main(String[] args) {
        int a = 17;
        int b = 5;
        System.out.println((a + b) + "," + (a - b) + "," + (a * b) + "," + (a / b) + "," + (a % b));
        System.out.println((a & b) + "," + (a | b) + "," + (a ^ b) + "," + (~a));
        System.out.println((a << 2) + "," + (a >> 1) + "," + ((-16) >>> 2));
        int max = Integer.MAX_VALUE;
        System.out.println("overflow:" + (max + 1));

        long la = 1_000_000_000_000L;
        long lb = 333_333_333_333L;
        System.out.println((la + lb) + "," + (la - lb) + "," + (la / 7L) + "," + (la >> 3));

        double da = 3.5;
        double db = 1.25;
        System.out.println((da + db) + "," + (da * db) + "," + (da / db));

        boolean t = true;
        boolean f = false;
        System.out.println((t && !f) + "," + (f || t) + "," + (t ^ f));
    }
}
