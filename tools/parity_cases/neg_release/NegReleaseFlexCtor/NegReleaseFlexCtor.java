class NegReleaseFlexCtor {
    static class Base {
        final int value;

        Base(int value) {
            this.value = value;
        }
    }

    static class Sub extends Base {
        final int raw;

        Sub(int raw) {
            if (raw < 0) {
                throw new IllegalArgumentException("raw");
            }
            this.raw = raw;
            super(raw * 2);
        }
    }

    public static void main(String[] args) {
        Sub s = new Sub(5);
        System.out.println(s.raw + ":" + s.value);
    }
}
