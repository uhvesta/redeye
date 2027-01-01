class PatternSwitchExprLeak {
    void m(int x, Object o, Object y) {
        if (switch (x) {
            case 1 -> o instanceof String a;
            default -> false;
        } && y instanceof Integer b) {
            System.out.println(a);
        }
    }
}
