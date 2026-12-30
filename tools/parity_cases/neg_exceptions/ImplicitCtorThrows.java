class A { A() throws Exception { } }
class B extends A { }
class C extends A { C() { } }
class D { int x = f(); int f() throws Exception { return 1; } }
