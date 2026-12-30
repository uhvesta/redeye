class InnerPrivateAccess {
    private int p = 5;
    class In { void inc() { p++; p += 2; } }

    public static void main(String[] args) {
        InnerPrivateAccess t = new InnerPrivateAccess();
        t.new In().inc();
        System.out.println(t.p);
    }
}
