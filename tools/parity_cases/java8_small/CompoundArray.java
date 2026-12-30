class CompoundArray {
    static int n;
    static int i() { n++; return 0; }

    public static void main(String[] args) {
        int[] a = {1};
        a[i()] += 2;
        a[i()]++;
        System.out.println(a[0]);
        System.out.println(n);
        long[] b = {1};
        b[0] *= 3;
        System.out.println(b[0]--);
        System.out.println(b[0]);
    }
}
