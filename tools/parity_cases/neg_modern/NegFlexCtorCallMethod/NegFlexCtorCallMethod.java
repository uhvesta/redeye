class NegFlexCtorCallMethod {
    static class Base {
        Base(int x) {
        }
    }

    static class Sub extends Base {
        int helper() {
            return 1;
        }

        Sub() {
            int y = helper();
            super(y);
        }
    }
}
