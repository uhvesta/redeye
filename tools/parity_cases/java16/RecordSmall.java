class RecordSmall {
    record P(int x, String s) { }

    public static void main(String[] args) {
        P p = new P(1, "a");
        System.out.println(p);
        System.out.println(p.x() + p.s());
        System.out.println(p.equals(new P(1, "a")));
    }
}
