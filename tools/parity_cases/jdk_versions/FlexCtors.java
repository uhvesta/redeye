class FlexCtors {
    static class Base {
        final String s;
        Base(String s) { this.s = s; }
    }

    static class Sub extends Base {
        final int k;
        Sub(int v) {
            if (v < 0) throw new IllegalArgumentException();
            int t = v * 2;
            this.k = t;
            super(Integer.toString(t));
        }
    }

    public static void main(String[] args) {
        Sub sub = new Sub(4);
        System.out.println(sub.k + "," + sub.s);
    }
}
