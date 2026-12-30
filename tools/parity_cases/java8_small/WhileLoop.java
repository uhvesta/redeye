class WhileLoop {
    public static void main(String[] args) {
        int n = 100, c = 0;
        while (n > 1) { n /= 2; c++; }
        System.out.println(c);
    }
}
