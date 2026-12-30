class LocalClassCapture {
    public static void main(String[] args) {
        int k = 7;
        class L { int m; L(int m) { this.m = m; } int f() { return k * m; } }
        System.out.println(new L(3).f());
    }
}
