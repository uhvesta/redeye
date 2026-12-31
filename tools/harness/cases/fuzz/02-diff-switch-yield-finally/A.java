public class A {
    static int f(int k) {
        return switch (k) {
            case 2 -> {
                try {
                    if (k == 2) yield 99;
                    yield 0;
                } finally {
                    System.out.println("Z");
                }
            }
            default -> -1;
        };
    }
    public static void main(String[] args) { System.out.println(f(2)); }
}
