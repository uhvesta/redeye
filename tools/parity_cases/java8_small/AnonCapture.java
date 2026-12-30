class AnonCapture {
    interface F { long f(); }

    public static void main(String[] args) {
        long k = 7;
        int j = 2;
        F f = new F() { public long f() { return k + j; } };
        System.out.println(f.f());
    }
}
