public class DeadIndyConcat {
    private static final boolean ENABLED = false;

    public static String maybe(String name) {
        if (!ENABLED) {
            return name;
        }
        return "prefix/" + name + ".class";
    }
}
