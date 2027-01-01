class OverrideIncompatibleTyVarReturn {
    interface I<T> {
        T get();
    }

    static class C<T> implements I<T> {
        public String get() {
            return "";
        }
    }
}
