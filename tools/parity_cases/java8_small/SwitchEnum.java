class SwitchEnum {
    enum E { A, B }
    static int f(E e) { switch (e) { case A: return 1; case B: return 2; } return 0; }

    public static void main(String[] args) {
        System.out.println(f(E.A));
        System.out.println(f(E.B));
    }
}
