class RecordPatternSmall {
    record P(int x, Object o) { }

    public static void main(String[] args) {
        Object o = new P(3, "s");
        if (o instanceof P(int x, String s)) System.out.println(x + s);
    }
}
