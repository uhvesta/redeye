class NullDeref {
    static String s;

    public static void main(String[] args) {
        try { s.length(); } catch (NullPointerException e) { System.out.println("npe"); }
    }
}
