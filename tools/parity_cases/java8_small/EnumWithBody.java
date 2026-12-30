class EnumWithBody {
    enum E { A { int v() { return 1; } }; abstract int v(); }

    public static void main(String[] args) {
        System.out.println(E.A.v());
        System.out.println(E.A.getClass().getName());
    }
}
