class NonFinalFieldNarrow {
    int field = 1;

    void f() {
        byte b = field;
    }
}
