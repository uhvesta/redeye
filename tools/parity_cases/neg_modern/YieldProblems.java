class T {
    int f(int i) {
        return switch (i) { case 1 -> { System.out.println(); } default -> 2; };
    }
    int g(int i) { while (true) { int x = switch (i) { case 1 -> { break; } default -> { return 1; } }; } }
}
