class IntOverflow {
    public static void main(String[] args) {
        int m = Integer.MAX_VALUE;
        m++;
        System.out.println(m);
        System.out.println(Integer.MIN_VALUE);
        System.out.println(Long.MAX_VALUE);
    }
}
