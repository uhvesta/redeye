class T {
    void f() {
        { int x = 1; }
        x = 2;
        for (int i = 0; i < 1; i++) { }
        System.out.println(i);
    }
}
