import java.util.function.*;
class T {
    Function<String, Integer> f = s -> s;
    Runnable r = () -> { return 1; };
    Supplier<String> q = () -> { };
}
