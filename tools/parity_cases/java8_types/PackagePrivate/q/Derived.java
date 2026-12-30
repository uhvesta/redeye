package q;

import p.Base;
import static java.lang.Math.*;
import static java.util.Map.Entry;

public class Derived extends Base {
    String pkg() { return "derived-pkg"; }
    @Override protected String hook() { return super.hook() + "+derived"; }
    class In {
        String read() { return prot + sprot + hook() + Derived.super.hook(); }
        void write() { prot++; prot += 5; sprot += "!"; }
    }
    Runnable lam() { return () -> { prot *= 2; System.out.println(super.hook() + prot); }; }

    public static void main(String[] args) {
        Derived d = new Derived();
        In i = d.new In();
        System.out.println(i.read());
        i.write();
        System.out.println(i.read());
        d.lam().run();
        System.out.println(d.callPkg() + d.pkg());
        System.out.println(new Tool() { }.t());
        System.out.println(max(abs(-3), 2) + " " + (PI > 3));
        Entry<String, Integer> e = new java.util.AbstractMap.SimpleEntry<>("k", 1);
        System.out.println(e.getKey());
    }
}
