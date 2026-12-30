import java.util.*;
import java.util.function.*;

class Captures {
    int field = 5;

    IntSupplier useThis() { return () -> field * 2; }

    IntSupplier all(int p, long q, double d, String s, byte b) {
        int local = p + 1;
        return () -> (int) (local + q + d + s.length() + b + field);
    }

    static Supplier<String> loop(List<String> names) {
        List<Supplier<String>> l = new ArrayList<>();
        for (String n : names) l.add(() -> n + "!");
        StringBuilder sb = new StringBuilder();
        for (Supplier<String> s : l) sb.append(s.get());
        String done = sb.toString();
        return () -> done;
    }

    public static void main(String[] args) {
        Captures c = new Captures();
        IntSupplier s = c.useThis();
        c.field = 9;
        System.out.println(s.getAsInt());
        System.out.println(c.all(1, 2L, 3.5, "four", (byte) 5).getAsInt());
        System.out.println(loop(Arrays.asList("a", "b")).get());
        int[] counter = {0};
        Runnable inc = () -> counter[0]++;
        inc.run();
        inc.run();
        System.out.println(counter[0]);
        int base = 10;
        Function<Integer, IntUnaryOperator> f = a -> b -> a * base + b;
        System.out.println(f.apply(2).applyAsInt(3));
    }
}
