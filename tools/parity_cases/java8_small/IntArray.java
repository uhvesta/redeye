class IntArray {
    public static void main(String[] args) {
        int[] a = {3, 1, 2};
        a[0] += a[1];
        a[2]++;
        System.out.println(a[0] + a[2]);
        System.out.println(a.length);
    }
}
