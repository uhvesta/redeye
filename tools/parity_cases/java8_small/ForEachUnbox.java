class ForEachUnbox {
    public static void main(String[] args) {
        long t = 0;
        for (int x : java.util.Arrays.asList(1, 2, 3)) t += x;
        System.out.println(t);
    }
}
