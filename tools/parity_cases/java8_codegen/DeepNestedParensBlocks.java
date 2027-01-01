class DeepNestedParensBlocks {
    static int deepParens(int x) {
        return ((((((((((((((((((((((((((((((((
               ((((((((((((((((((((((((((((((((
                   x + 1
               ))))))))))))))))))))))))))))))))
               )))))))))))))))))))))))))))))))) * 2;
    }

    static boolean deepBoolParens(boolean b) {
        return !((((((((((((((((((((((((((((((((
                   !b
               ))))))))))))))))))))))))))))))));
    }

    static int deepBlocks(int x) {
        int acc = x;
        { int a0 = acc + 1;
        { int a1 = a0 + 1;
        { int a2 = a1 + 1;
        { int a3 = a2 + 1;
        { int a4 = a3 + 1;
        { int a5 = a4 + 1;
        { int a6 = a5 + 1;
        { int a7 = a6 + 1;
        { int a8 = a7 + 1;
        { int a9 = a8 + 1;
        { int b0 = a9 + 1;
        { int b1 = b0 + 1;
        { int b2 = b1 + 1;
        { int b3 = b2 + 1;
        { int b4 = b3 + 1;
        { int b5 = b4 + 1;
        { int b6 = b5 + 1;
        { int b7 = b6 + 1;
        { int b8 = b7 + 1;
        { int b9 = b8 + 1;
        { int c0 = b9 + 1;
        { int c1 = c0 + 1;
        { int c2 = c1 + 1;
        { int c3 = c2 + 1;
        { int c4 = c3 + 1;
        { int c5 = c4 + 1;
        { int c6 = c5 + 1;
        { int c7 = c6 + 1;
        { int c8 = c7 + 1;
        { int c9 = c8 + 1;
            acc = c9;
        }}}}}}}}}}}}}}}}}}}}}}}}}}}}}}
        return acc;
    }

    static int deepTernary(int n) {
        return n == 0 ? 0
            : n == 1 ? 1
            : n == 2 ? 2
            : n == 3 ? 3
            : n == 4 ? 4
            : n == 5 ? 5
            : n == 6 ? 6
            : n == 7 ? 7
            : n == 8 ? 8
            : n == 9 ? 9
            : n == 10 ? 10
            : n == 11 ? 11
            : n == 12 ? 12
            : n == 13 ? 13
            : n == 14 ? 14
            : n == 15 ? 15
            : n == 16 ? 16
            : n == 17 ? 17
            : n == 18 ? 18
            : n == 19 ? 19
            : n == 20 ? 20
            : n == 21 ? 21
            : n == 22 ? 22
            : n == 23 ? 23
            : -1;
    }

    public static void main(String[] args) {
        System.out.println(
            deepParens(4) + " "
            + deepBoolParens(true) + " "
            + deepBlocks(10) + " "
            + deepTernary(0) + " "
            + deepTernary(17) + " "
            + deepTernary(23) + " "
            + deepTernary(99)
        );
    }
}
