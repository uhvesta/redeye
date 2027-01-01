import java.util.function.Supplier;

class A {
    void m(String... xs) {}
}

class UnboundVarargsMrefZeroArg {
    Supplier<Object> s = A::m;
}
