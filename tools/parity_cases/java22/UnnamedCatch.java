class UnnamedCatch {
    public static void main(String[] args) {
        try { Integer.parseInt("x"); } catch (NumberFormatException _) { System.out.println("nfe"); }
    }
}
