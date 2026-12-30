import java.util.Arrays;

class Arrays1 {
    static long[] ls = new long[3]; static Object[] os = {1, "two", 'c', new int[] {4}};
    static int count(Object... xs) { return xs.length; }
    int legacy()[] { return new int[] {9}; }
    public static void main(String[] args) {
        int[] i = {1, 2, 3}; byte[] b = {1, (byte) 200}; char[] c = {'a', 98}; boolean[] z = {true, false}; float[] f = {1, 2.5f}; double[] d = {1, 'a'}; short[] s = {-1}; String[][] m = {{"a"}, null, {}};
        System.out.println(Arrays.toString(i) + Arrays.toString(b) + Arrays.toString(c) + Arrays.toString(z) + Arrays.toString(f) + Arrays.toString(d) + Arrays.toString(s) + Arrays.deepToString(m));
        z[1] = !z[0] | z[0]; b[0] = b[1]; c[0]++; ls[1] = i[2]; System.out.println(z[1] + " " + b[0] + c[0] + ls[1]);
        int[][][] cube = new int[2][3][]; cube[1][2] = new int[4]; cube[1][2][3] = 5; System.out.println(cube[1][2][3] + cube[0].length + "" + cube[0][0]);
        long[][] ll = new long[2][2]; ll[1][1] += 5; ll[1][1]++; System.out.println(ll[1][1]);
        System.out.println(os.length + count() + count((Object[]) new String[] {"a", "b"}) + count(1, 2) + ((int[]) os[3])[0]);
        int e[] = {1}, g = 2; System.out.println(e[0] + g + new Arrays1().legacy()[0]);
        System.out.println(int[].class + " " + String[][].class.getName() + " " + void.class + " " + i.getClass().getSimpleName() + i.clone()[1]);
        Object[] cov = new String[1]; try { cov[0] = 1; } catch (ArrayStoreException x) { System.out.println(x.getMessage()); }
        Object o = i; System.out.println(((int[]) o).length + " " + (o instanceof int[]) + (o instanceof long[]) + (cov instanceof Object[]));
        int[] copy = i; copy[0] = 100; System.out.println(i[0]); final int[] fin = {}; System.out.println(fin.length);
    }
}
