class Assert {
    public static void main(String[] args) {
        try { assert args.length > 0 : "none"; } catch (AssertionError e) { System.out.println(e.getMessage()); }
    }
}
