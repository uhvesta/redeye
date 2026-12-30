class StaticImportAndQualified {
    public static void main(String[] args) {
        System.out.println(java.lang.Math.max(1, 2));
        System.out.println(java.util.Map.Entry.class.getSimpleName());
        System.out.println(Math.PI > 3);
    }
}
