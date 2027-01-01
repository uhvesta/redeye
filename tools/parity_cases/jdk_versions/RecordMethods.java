record RecordMethods(int a, String b, double c, int[] arr) {
    public static void main(String[] args) {
        RecordMethods r = new RecordMethods(1, "x", 2.0, new int[] { 3 });
        System.out.println(r.equals(r) + "," + (r.hashCode() == r.hashCode()) + "," + r.a());
    }
}
