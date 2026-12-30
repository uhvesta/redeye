interface PrivateInterfaceMethods {
    private int hidden(int x) { return x + sHidden(); }
    private static int sHidden() { return 100; }
    default int open(int x) { java.util.function.IntSupplier s = () -> hidden(x); return s.getAsInt() + this.hidden(1); }
    static int st() { return sHidden() * 2; }
    static void main(String[] args) {
        System.out.println(new PrivateInterfaceMethods() { }.open(5) + " " + st());
    }
}
