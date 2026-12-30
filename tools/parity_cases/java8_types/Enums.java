import java.util.*;

class Enums {
    enum Color { RED, GREEN, BLUE; Color next() { return values()[(ordinal() + 1) % values().length]; } }
    enum Op {
        ADD("+") { int go(int a, int b) { return a + b; } },
        SUB("-") { int go(int a, int b) { return a - b; } };
        final String sym;
        private static final Map<String, Op> BY = new HashMap<>();
        static { for (Op o : values()) BY.put(o.sym, o); }
        Op(String s) { sym = s; }
        abstract int go(int a, int b);
        static Op of(String s) { return BY.get(s); }
    }
    enum Empty { }
    enum Single { ONE { public String toString() { return "uno"; } } }

    static String sw(Color c) {
        switch (c) {
            case RED: return "r";
            case BLUE: { String s = "b"; return s; }
            default: return "?";
        }
    }
    static int fall(Color c) {
        int n = 0;
        switch (c) { case RED: n += 1; case GREEN: n += 10; break; case BLUE: n += 100; }
        return n;
    }

    public static void main(String[] args) {
        for (Color c : Color.values()) System.out.println(c + sw(c) + fall(c) + c.next());
        System.out.println(Op.of("-").go(5, 3) + " " + Op.ADD.go(5, 3) + Op.ADD.getClass().getSuperclass().getSimpleName() + Op.SUB.getDeclaringClass().getSimpleName());
        System.out.println(Empty.values().length + " " + Single.ONE + Single.valueOf("ONE").ordinal());
        try { sw(null); } catch (NullPointerException e) { System.out.println("npe"); }
        try { Color.valueOf("X"); } catch (IllegalArgumentException e) { System.out.println(e.getMessage()); }
        System.out.println(new EnumMap<Color, Integer>(Collections.singletonMap(Color.RED, 1)));
    }
}
