class TernaryInt {
    public static void main(String[] args) {
        int x = args.length == 0 ? 5 : 6;
        System.out.println(x);
        System.out.println(x > 5 ? "big" : "small");
    }
}
