class TryFinallyReturn {
    static int f() { int x = 1; try { return x; } finally { x = 2; System.out.println("fin"); } }

    public static void main(String[] args) {
        System.out.println(f());
    }
}
