class Outer {
    private int secret = 41;

    private int secretAdd(int delta) {
        return this.secret + delta;
    }

    class Inner {
        private int secret = 100;

        int readOuter() {
            return Outer.this.secret;
        }

        int callOuterPrivate() {
            return Outer.this.secretAdd(1);
        }

        int sumBoth() {
            return this.secret + Outer.this.secret;
        }
    }

    static class StaticNested {
        static int peekOuter(Outer o) {
            return o.secret;
        }
    }
}

class Main {
    public static void main(String[] args) {
        Outer o = new Outer();
        Outer.Inner inner = o.new Inner();
        System.out.println("outer=" + inner.readOuter());
        System.out.println("call=" + inner.callOuterPrivate());
        System.out.println("sum=" + inner.sumBoth());
        System.out.println("static=" + Outer.StaticNested.peekOuter(o));
    }
}
