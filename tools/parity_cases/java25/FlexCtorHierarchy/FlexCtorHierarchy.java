class FlexCtorHierarchy {
    static class Root<T> {
        final T value;

        Root(T value) {
            this.value = value;
            hook();
        }

        void hook() {
        }
    }

    static class Mid<T> extends Root<T> {
        final String label;

        Mid(T value, String label) {
            if (label == null || label.isEmpty()) {
                throw new IllegalArgumentException("label");
            }
            this.label = label;
            super(value);
        }
    }

    static class Leaf<T> extends Mid<T> {
        final int pre;
        int afterInit = 7;

        Leaf(T value) {
            if (value == null) {
                throw new IllegalArgumentException("value");
            }
            int code = value.toString().length();
            this(value, code);
        }

        Leaf(T value, int code) {
            if (code < 0) {
                throw new IllegalArgumentException("code");
            }
            this.pre = code * 10;
            super(value, "L" + code);
        }

        @Override
        void hook() {
            System.out.println("hook:" + label + ":" + pre + ":" + afterInit);
        }
    }

    public static void main(String[] args) {
        Leaf<String> a = new Leaf<>("abc");
        System.out.println("done:" + a.value + ":" + a.label + ":" + a.pre + ":" + a.afterInit);
        Leaf<Integer> b = new Leaf<>(42, 5);
        System.out.println("done:" + b.value + ":" + b.label + ":" + b.pre + ":" + b.afterInit);
    }
}
