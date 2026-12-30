package q;
import p.A;
class B {
    void f(A a) {
        a.pkg = 1;
        a.prot = 2;
        new A(1);
        p.A.Hidden h;
    }
}
