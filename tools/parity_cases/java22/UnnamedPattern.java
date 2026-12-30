class UnnamedPattern {
    record P(int x, int y) { }

    public static void main(String[] args) {
        Object o = new P(3, 4);
        if (o instanceof P(int x, _)) System.out.println(x);
    }
}
