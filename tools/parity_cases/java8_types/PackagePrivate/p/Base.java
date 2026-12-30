package p;

public class Base {
    protected int prot = 3;
    protected static String sprot = "sp";
    protected String hook() { return "base-hook"; }
    String pkg() { return "base-pkg"; }
    public String callPkg() { return pkg(); }
    protected static class Tool { public Tool() { } public String t() { return "tool"; } }
    protected Base() { }
}
