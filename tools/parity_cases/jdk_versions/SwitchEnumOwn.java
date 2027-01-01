class SwitchEnumOwn {
    enum E { A, B, C }

    static int expr(E e) {
        return switch (e) {
            case A -> 1;
            case B -> 2;
            case C -> 3;
        };
    }

    static int stmt(E e) {
        switch (e) {
            case A: return 10;
            case B: return 20;
            default: return 30;
        }
    }

    public static void main(String[] args) {
        System.out.println(expr(E.B) + "," + stmt(E.C));
    }
}
