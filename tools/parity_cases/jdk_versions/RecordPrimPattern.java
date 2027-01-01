class RecordPrimPattern {
    record R(int x, long y, double d) { }

    static int inst(Object o) {
        return o instanceof R(int x, long y, double d) ? x + (int) y + (int) d : 0;
    }

    static int sw(Object o) {
        return switch (o) {
            case R(int x, long y, double d) -> x;
            default -> 0;
        };
    }

    public static void main(String[] args) {
        R r = new R(2, 3L, 4.0);
        System.out.println(inst(r) + "," + sw(r));
    }
}
