import java.util.function.*;
class T {
    IntUnaryOperator f = x -> { if (x > 0) return 1; };
    int g() { int k; Runnable r = () -> { int z = k; }; return 0; }
}
