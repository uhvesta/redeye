class TryWithResource {
    static class R implements AutoCloseable { public void close() { System.out.println("close"); } }

    public static void main(String[] args) {
        try (R r = new R()) { System.out.println("body"); }
    }
}
