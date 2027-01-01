class NonConstFinalNarrow {
    void f() {
        final int runtime = hashCode();
        byte b = runtime;
    }
}
