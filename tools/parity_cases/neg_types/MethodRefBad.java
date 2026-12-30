import java.util.function.*;
class T {
    Function<String, Integer> f = String::nope;
    Supplier<Integer> g = String::length;
}
