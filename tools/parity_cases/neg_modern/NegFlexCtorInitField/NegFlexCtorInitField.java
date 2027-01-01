class NegFlexCtorInitField {
    static class Base {
        Base() {
        }
    }

    static class Sub extends Base {
        int count = 1;

        Sub() {
            this.count = 2;
            super();
        }
    }
}
