class A { A(int x) { } }
class B extends A { }
class C extends A { C() { } }
class D { D() { this(1); } D(int a) { this(); } }
