class T {
    void f(int i) {
        switch (i) { case 1 -> f(1); case 2: f(2); }
    }
}
