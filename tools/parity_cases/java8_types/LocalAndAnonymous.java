import java.util.*;

class LocalAndAnonymous {
    int f = 1;
    interface Shape { int area(); }
    static abstract class Named { final String n; Named(String n) { this.n = n; init(); } void init() {} abstract String show(); }

    Shape make(int w, long h) {
        int extra = f;
        class Rect implements Shape {
            final int k;
            Rect(int k) { this.k = k; }
            Rect() { this(1); }
            public int area() { return (int) (w * h) * k + extra + f; }
            Rect twice() { return new Rect(k * 2); }
        }
        return new Rect(3).twice();
    }

    static int fact(int n) {
        class F { int go(int k) { return k <= 1 ? 1 : k * new F().go(k - 1); } }
        return new F().go(n);
    }

    public static void main(String[] args) {
        System.out.println(new LocalAndAnonymous().make(2, 5L).area());
        System.out.println(fact(5));
        String cap = "captured";
        Named n = new Named("ctor-arg") {
            int count = 5;
            { count++; }
            void init() { System.out.println("init sees " + cap + count); }
            String show() { return n + cap + count; }
        };
        System.out.println(n.show());
        Iterator<Integer> it = new Iterator<Integer>() {
            int i = 0;
            public boolean hasNext() { return i < 3; }
            public Integer next() { return i++; }
        };
        while (it.hasNext()) System.out.print(it.next() + " ");
        System.out.println();
        Object o = new Object() { int hidden = 8; public String toString() { return "anon" + hidden + new Object() { public String toString() { return cap; } }; } };
        System.out.println(o);
        System.out.println(new Object() { int go() { return 77; } }.go());
        System.out.println(o.getClass().getName() + " " + o.getClass().isAnonymousClass() + " " + o.getClass().getEnclosingMethod().getName());
    }
}
