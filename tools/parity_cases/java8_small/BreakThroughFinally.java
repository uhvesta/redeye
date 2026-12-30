class BreakThroughFinally {
    public static void main(String[] args) {
        for (int i = 0; ; i++) { try { if (i == 1) break; } finally { System.out.println("f" + i); } }
    }
}
