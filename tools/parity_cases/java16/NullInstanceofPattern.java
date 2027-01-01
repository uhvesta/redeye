class NullInstanceofPattern {
    static int count;

    static boolean bump() {
        count++;
        return true;
    }

    public static void main(String[] args) {
        boolean r1 = null instanceof String s;
        boolean r2 = (bump() ? null : null) instanceof String s;
        boolean r3 = false;
        if (null instanceof String s) {
            r3 = s.isEmpty();
        }
        System.out.println(r1 + " " + r2 + " " + r3 + " " + count);
    }
}
