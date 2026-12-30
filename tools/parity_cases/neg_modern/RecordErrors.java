record R(int x) {
    int y;
    R(String s) { }
    public long x() { return 1; }
}
record Q(int a) { Q { this.a = a; } }
record P(int a) extends Object { }
