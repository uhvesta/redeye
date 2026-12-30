class TwrVarSmall {
    static class R implements AutoCloseable { public void close() { System.out.println("close"); } }

    public static void main(String[] args) {
        R r = new R();
        try (r) { System.out.println("body"); }
    }
}
