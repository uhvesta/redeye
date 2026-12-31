class AnonInSuperOfInner {
    int f = 7;

    interface Next { int next(int x); }

    class Base {
        final Next n;
        Base(Next n) { this.n = n; }
        Base(Object o, int i) { this.n = null; }
    }

    static class SBase {
        final Next n;
        SBase(Next n) { this.n = n; }
    }

    static class StaticSub extends SBase {
        StaticSub() {
            super(new Next() { public int next(int x) { return x + 1; } });
        }
    }

    class Inner extends Base {
        Inner() {
            super(new Next() { public int next(int x) { return x; } });
        }
    }

    class InnerUsesOuter extends Base {
        InnerUsesOuter() {
            super(new Next() { public int next(int x) { return x + f; } });
        }
    }

    class InnerCond extends Base {
        InnerCond(boolean b) {
            super(b ? new Next() { public int next(int x) { return x + 2; } } : null);
        }
    }

    class InnerThis {
        final Next n;
        InnerThis(Next n) { this.n = n; }
        InnerThis() {
            this(new Next() { public int next(int x) { return x + 3; } });
        }
    }

    class Mid {
        int m = 11;
        class Deep extends Base {
            Deep() {
                super(new Next() { public int next(int x) { return x + m + f; } });
            }
        }
        class DeepUnused extends Base {
            DeepUnused() {
                super(new Next() { public int next(int x) { return x + 4; } });
            }
        }
    }

    public static void main(String[] args) {
        AnonInSuperOfInner a = new AnonInSuperOfInner();
        System.out.println(new StaticSub().n.next(1));
        System.out.println(a.new Inner().n.next(1));
        System.out.println(a.new InnerUsesOuter().n.next(1));
        System.out.println(a.new InnerCond(true).n.next(1));
        System.out.println(a.new InnerThis().n.next(1));
        Mid mid = a.new Mid();
        System.out.println(mid.new Deep().n.next(1));
        System.out.println(mid.new DeepUnused().n.next(1));
    }
}
