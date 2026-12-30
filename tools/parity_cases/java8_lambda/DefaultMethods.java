interface Named {
    String name();
    default String hello() { return "hello " + name(); }
    static Named of(String s) { return () -> s; }
}
interface Loud extends Named {
    default String hello() { return Named.super.hello().toUpperCase(); }
}
interface Other { default String hello() { return "other"; } }

class DefaultMethods implements Loud, Other {
    public String name() { return "dm"; }
    public String hello() { return Loud.super.hello() + "/" + Other.super.hello(); }

    public static void main(String[] args) {
        System.out.println(new DefaultMethods().hello());
        System.out.println(Named.of("static").hello());
        Loud l = () -> "lambda";
        System.out.println(l.hello());
    }
}
