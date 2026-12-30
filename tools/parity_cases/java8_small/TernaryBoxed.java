class TernaryBoxed {
    public static void main(String[] args) {
        Integer a = 5;
        Object o = args.length == 0 ? a : "s";
        System.out.println(o);
        Object n = args.length == 0 ? 1 : 2.0;
        System.out.println(n);
    }
}
