package m.impl;

public class Impl implements Runnable, m.api.Api {
    public void run() { System.out.println(level()); }
    public java.util.logging.Level level() { return java.util.logging.Level.INFO; }
    public static void main(String[] args) { new Impl().run(); }
}
