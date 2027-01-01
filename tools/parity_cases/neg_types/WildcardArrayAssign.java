class WildcardArrayAssign {
    static class Box<T> {
        T[] toArray() { return null; }
    }

    void test(Box<? super Number> boxOfSuperNumber) {
        Number[] xs = boxOfSuperNumber.toArray();
    }
}
