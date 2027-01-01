class StaticHideIncompatibleReturn {
    static class Base {
        static int f() {
            return 0;
        }
    }

    static class Sub extends Base {
        static String f() {
            return "";
        }
    }
}
