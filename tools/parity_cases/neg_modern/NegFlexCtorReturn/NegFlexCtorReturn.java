class NegFlexCtorReturn {
    static class Base {
        Base(int x) {
        }
    }

    static class Sub extends Base {
        Sub(int x) {
            if (x < 0) {
                return;
            }
            super(x);
        }
    }
}
