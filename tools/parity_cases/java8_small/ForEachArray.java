class ForEachArray {
    public static void main(String[] args) {
        int s = 0;
        for (int x : new int[] {1, 2, 3}) s += x;
        System.out.println(s);
    }
}
