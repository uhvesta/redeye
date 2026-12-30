class BoxVal {
    int x = 5;
}

class Main {
    public static void main(String[] args) {
        // Class literals: reference, primitive, void, multi-dim array
        System.out.println(String.class.getName());
        System.out.println(int.class.getName());
        System.out.println(void.class.getName());
        System.out.println(int[][].class.getName());

        // Multi-dimensional array allocation (multianewarray)
        int[][] grid = new int[3][4];
        for (int r = 0; r < 3; r++) {
            for (int c = 0; c < 4; c++) {
                grid[r][c] = r * 10 + c;
            }
        }
        System.out.println(grid.length + "x" + grid[0].length + ":" + grid[2][3]);

        // Compound array assignment with side-effecting index (must increment i ONCE)
        int[] a = new int[] { 1, 2, 3, 4 };
        int i = 1;
        a[i++] += 10;
        System.out.println("i=" + i + " a[1]=" + a[1] + " a[2]=" + a[2]);

        // Unsigned right shift compound assignment (>>>=)
        int neg = -16;
        neg >>>= 2;
        System.out.println("neg>>>=2:" + neg);

        int[] b = new int[] { -8 };
        b[0] >>>= 1;
        System.out.println("b[0]>>>=1:" + b[0]);

        // Compound field assignment
        BoxVal bv = new BoxVal();
        bv.x *= 3;
        bv.x += 2;
        System.out.println("bv.x=" + bv.x);
    }
}
