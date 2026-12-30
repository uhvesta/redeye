class MultiArray {
    public static void main(String[] args) {
        int[][] a = new int[2][3];
        a[1][2] = 4;
        System.out.println(a[1][2]);
        long[][] b = {{1}, {2, 3}};
        System.out.println(b[1][1]);
    }
}
