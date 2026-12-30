class ThrowChecked {
    static void f() throws java.io.IOException { throw new java.io.IOException("io"); }

    public static void main(String[] args) {
        try { f(); } catch (java.io.IOException e) { System.out.println(e.getMessage()); }
    }
}
