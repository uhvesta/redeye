class LabelsAndLoops {
    public static void main(String[] args) {
        StringBuilder sb = new StringBuilder();
        a: for (int i = 0; i < 4; i++) { b: for (int j = 0; ; j++) { if (j == 2) continue a; if (i == 2) break b; if (i == 3) break a; sb.append(i).append(j).append(' '); } sb.append("| "); }
        System.out.println(sb);
        block: { if (args.length == 0) break block; System.out.println("unreached"); }
        lab: if (args.length == 0) { break lab; }
        for (int i = 0, j = 10; i < j; i += 3, j--) System.out.print(i * j + " ");
        System.out.println();
        int n = 0; do n += 2; while (n < 7); System.out.println(n);
        l: do { n--; if (n % 2 == 0) continue l; if (n < 3) break; } while (n > 0); System.out.println(n);
        int[][] g = {{1, 2}, {3}, {}}; int s = 0;
        o: for (int[] r : g) for (int x : r) { if (x == 2) continue o; s += x; } System.out.println(s);
        for (char c : "hey".toCharArray()) System.out.print((char) (c + 1)); System.out.println();
        for (long x : new int[] {1, 2}) System.out.print(x + "L "); for (Integer x : new int[] {3}) System.out.print(x); for (int x : java.util.Arrays.asList(4, 5)) System.out.print(x); System.out.println();
        for (;;) break;
        w: while (true) { switch (n) { case 0: break w; default: n--; if (n < 0) break w; continue w; } } System.out.println(n);
    }
}
