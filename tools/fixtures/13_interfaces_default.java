interface Greeter {
    String name();

    default String greet() {
        return "hello, " + name();
    }

    static String banner(Greeter g) {
        return "[" + g.greet() + "]";
    }
}

class FormalGreeter implements Greeter {
    private final String who;

    FormalGreeter(String who) {
        this.who = who;
    }

    @Override
    public String name() {
        return who;
    }
}

class LoudGreeter implements Greeter {
    private final String who;

    LoudGreeter(String who) {
        this.who = who;
    }

    @Override
    public String name() {
        return who;
    }

    @Override
    public String greet() {
        return Greeter.super.greet().toUpperCase() + "!";
    }
}

class Main {
    public static void main(String[] args) {
        Greeter g1 = new FormalGreeter("world");
        Greeter g2 = new LoudGreeter("redeye");
        System.out.println(Greeter.banner(g1));
        System.out.println(Greeter.banner(g2));
    }
}
