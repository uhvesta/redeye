class NegFlexCtorReadThis {
    static class Base {
        Base(int x) {
        }
    }

    static class Sub extends Base {
        int x;

        Sub() {
            int y = this.x;
            super(y);
        }
    }
}
