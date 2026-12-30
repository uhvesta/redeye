class GenericInterface {
    interface F<A, B> { B f(A a); }
    static class Len implements F<String, Integer> { public Integer f(String s) { return s.length(); } }

    public static void main(String[] args) {
        F<String, Integer> f = new Len();
        int n = f.f("four");
        System.out.println(n);
    }
}
