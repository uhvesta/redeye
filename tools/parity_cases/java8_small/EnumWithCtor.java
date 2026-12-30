class EnumWithCtor {
    enum E { A(1), B(2); final int v; E(int v) { this.v = v; } int dbl() { return v * 2; } }

    public static void main(String[] args) {
        System.out.println(E.B.dbl());
    }
}
