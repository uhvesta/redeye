abstract class A { abstract void m(); }
class B extends A { }
class C { abstract void z(); }
class D { void body(); }
class E { void f() { new A(); } abstract void q() { } }
