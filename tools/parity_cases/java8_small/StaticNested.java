class StaticNested {
    static class N { int v; N(int v) { this.v = v; } int get() { return v; } }

    public static void main(String[] args) {
        System.out.println(new N(4).get());
    }
}
