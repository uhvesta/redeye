class InnerClass {
    int x = 5;
    class In { int get() { return x; } }

    public static void main(String[] args) {
        System.out.println(new InnerClass().new In().get());
    }
}
