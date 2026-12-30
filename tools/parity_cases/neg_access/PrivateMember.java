class A { private int x; private void m() { } private A(int q) { } A() { } }
class T {
    void f(A a) {
        a.x = 1;
        a.m();
        new A(1);
    }
}
