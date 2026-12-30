sealed interface S permits A { }
record A() implements S { }
record B() implements S { }
class C { }
sealed class D permits C { }
