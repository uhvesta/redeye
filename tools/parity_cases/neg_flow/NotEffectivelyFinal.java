class T {
    void f() {
        int x = 1;
        x++;
        Runnable r = () -> System.out.println(x);
        int y = 0;
        Runnable q = () -> { y++; };
        int z = 0;
        new Object() { int g() { return z; } };
        z = 1;
    }
}
