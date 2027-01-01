class OrdinaryClassIO {
    static String wrap(String s) {
        return "[" + s + "]";
    }

    public static void main(String[] args) {
        IO.print("ord:");
        IO.println(wrap("ok"));
        IO.println();
        IO.println(7);
        java.lang.IO.println("qualified-ord");
    }
}
