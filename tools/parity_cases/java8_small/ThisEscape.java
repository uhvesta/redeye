class ThisEscape {
    int v = 3;
    ThisEscape self() { return this; }
    boolean same(ThisEscape o) { return this == o; }

    public static void main(String[] args) {
        ThisEscape t = new ThisEscape();
        System.out.println(t.self().v);
        System.out.println(t.same(t));
        System.out.println(t == null);
    }
}
