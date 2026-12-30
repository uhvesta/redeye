class FloatArg {
    static float f(float a) { return a * 2 + 1; }

    public static void main(String[] args) {
        System.out.println(f(1.5f));
        System.out.println(f(3));
    }
}
