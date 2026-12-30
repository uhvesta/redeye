class MultiCatch {
    public static void main(String[] args) {
        try { throw new IllegalStateException("m"); } catch (IllegalStateException | ArithmeticException e) { System.out.println(e.getMessage()); }
    }
}
