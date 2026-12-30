class SwitchExprEnum {
    enum E { A, B }
    static int f(E e) { return switch (e) { case A -> 1; case B -> 2; }; }

    public static void main(String[] args) {
        System.out.println(f(E.A) + f(E.B));
    }
}
