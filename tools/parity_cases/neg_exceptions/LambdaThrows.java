class T {
    Runnable r = () -> { throw new Exception(); };
    java.util.function.Supplier<Object> s = Class.forName("x")::getName;
}
