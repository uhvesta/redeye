class RecordCompact {
    record P(int x) { P { if (x < 0) x = 0; } static P of() { return new P(-1); } }

    public static void main(String[] args) {
        System.out.println(P.of().x());
    }
}
