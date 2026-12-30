class Outer {
    private final int secret;

    Outer(int secret) {
        this.secret = secret;
    }

    static class StaticNested {
        int val() {
            return 99;
        }
    }

    class Inner {
        int reveal() {
            return secret * 2;
        }
    }

    Runnable makeAnon(final int delta) {
        return new Runnable() {
            @Override
            public void run() {
                System.out.println("anon:" + (secret + delta));
            }
        };
    }
}

class Main {
    public static void main(String[] args) {
        Outer.StaticNested sn = new Outer.StaticNested();
        System.out.println("static:" + sn.val());

        Outer o = new Outer(21);
        Outer.Inner in = o.new Inner();
        System.out.println("inner:" + in.reveal());

        o.makeAnon(5).run();
    }
}
