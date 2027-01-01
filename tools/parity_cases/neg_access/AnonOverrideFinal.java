class Base {
    final void fin() { }
}

class AnonOverrideFinal {
    void test() {
        new Base() { void fin() { } };
        new Runnable() { void run() { } };
    }
}
