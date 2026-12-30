import java.util.function.*;

class InitializersAndCtors {
    static final Supplier<String> S = () -> "static";
    final Supplier<String> f = () -> "field" + this.id();
    int id() { return id; }
    final int id;
    final IntSupplier fromCtor;
    static { Runnable r = () -> System.out.println("clinit"); r.run(); }
    { Runnable r = () -> System.out.println("init"); r.run(); }
    InitializersAndCtors(int id) { this(id, () -> id * 3); }
    InitializersAndCtors(int id, IntSupplier s) { this.id = id; fromCtor = s; }
    enum Op implements IntBinaryOperator {
        PLUS((a, b) -> a + b), TIMES((a, b) -> a * b);
        final IntBinaryOperator f;
        Op(IntBinaryOperator f) { this.f = f; }
        public int applyAsInt(int a, int b) { return f.applyAsInt(a, b); }
    }

    public static void main(String[] args) {
        InitializersAndCtors x = new InitializersAndCtors(4);
        System.out.println(S.get() + x.f.get() + x.fromCtor.getAsInt());
        for (Op o : Op.values()) System.out.println(o + "=" + o.applyAsInt(3, 4));
    }
}
