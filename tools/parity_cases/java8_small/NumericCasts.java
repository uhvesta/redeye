class NumericCasts {
    public static void main(String[] args) {
        double d = 3.99;
        long l = (long) d;
        int i = (int) 1e20;
        System.out.println(l);
        System.out.println(i);
        System.out.println((float) l / 2);
    }
}
