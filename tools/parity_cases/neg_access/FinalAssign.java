class T {
    final int x = 1;
    static final int[] A = {1};
    void f(final int p) {
        x = 2;
        p = 3;
        A[0] = 5;
        A = null;
    }
}
