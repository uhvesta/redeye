class AnonSuperArgs {
    static class A { final String s; A(String s, int n) { this.s = s + n; } }

    public static void main(String[] args) {
        String cap = "c";
        System.out.println(new A("a", 1) { String t() { return s + cap; } }.t());
    }
}
