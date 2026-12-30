import java.util.*;

class Ternaries {
    static String ty(Object o) { return o.getClass().getSimpleName() + ":" + o; }
    static String p(int x) { return "int"; } static String p(long x) { return "long"; } static String p(char x) { return "char"; } static String p(double x) { return "double"; }
    static String p(byte x) { return "byte"; } static String p(short x) { return "short"; } static String p(Object x) { return "Object"; }
    static boolean T(boolean b) { return b; }

    public static void main(String[] args) {
        boolean t = T(true), f = T(false);
        int i = 98; char c = 'c'; byte b = 1; short s = 2; long l = 3; Integer I = 7; Character C = 'z'; Byte B = 4;
        System.out.println(ty(t ? 1 : 2.0));
        System.out.println(ty(t ? 'a' : 0) + ty(t ? 'a' : i) + ty(f ? 1 : 'b') + ty(t ? c : 70000));
        System.out.println(p(t ? b : s) + p(t ? b : 100) + p(t ? b : 1000) + p(t ? b : c) + p(t ? s : 'a') + p(t ? c : 98) + p(t ? i : l) + p(t ? I : 1) + p(t ? C : 5) + p(t ? B : s));
        System.out.println(ty(t ? I : "s") + ty(t ? I : Double.valueOf(2)) + ty(t ? (Object) I : 2.0) + ty(t ? null == null ? 1 : 2 : 3L));
        Integer n = null;
        try { int bad = t ? n : 0; System.out.println(bad); } catch (NullPointerException e) { System.out.println("npe"); }
        Integer ok = t ? null : 0; System.out.println(ok);
        Object o = f ? 1 : t ? "mid" : 'c'; System.out.println(ty(o));
        List<String> ls = t ? new ArrayList<>() : Collections.emptyList(); System.out.println(ls);
        Comparable<?> cmp = t ? "x" : 5; System.out.println(cmp);
        System.out.println((t ? "a" : "b").length() + (t ? new int[] {4} : new int[] {5})[0]);
        boolean bb = t ? f : t; System.out.println(bb);
        Boolean BB = t ? Boolean.TRUE : f; System.out.println(BB);
        if (t ? f : t) System.out.println("no"); else System.out.println("yes");
        while (f ? t : f) { }
        Number num = t ? Integer.valueOf(1) : Double.valueOf(2); System.out.println(num);
        Runnable r = t ? () -> System.out.println("lam") : null; r.run();
        long wide = t ? 1 : 2; System.out.println(wide);
        System.out.println(t ? 1 : f ? 2 : 3);
        char k = t ? 'q' : 1; System.out.println(k);
    }
}
