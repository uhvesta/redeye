class LambdaInInnerCtor {
    int f = 10;
    int g() { return f + 1; }

    class In {
        int h = 20;
        Runnable r = () -> System.out.println(g());

        In(int x) {
            r = () -> System.out.println(f + x);
        }

        In(int x, int y) {
            r = () -> System.out.println(y + f + h + x);
        }

        In() {
            r = () -> {
                Runnable q = () -> System.out.println(g());
                q.run();
            };
        }

        In(long l) {
            r = LambdaInInnerCtor.this::g;
        }

        In(char c) {
            r = new Runnable() { public void run() { System.out.println(g()); } };
        }

        {
            r = () -> System.out.println(g());
        }

        void m(int x) {
            r = () -> System.out.println(f + x);
        }
    }

    class Mid {
        int m = 30;
        class Deep {
            Runnable r;
            Deep(int x) {
                r = () -> System.out.println(x + f + m);
            }
            Deep() {
                r = () -> System.out.println(f);
            }
        }
    }

    public static void main(String[] args) {
        LambdaInInnerCtor a = new LambdaInInnerCtor();
        a.new In(5).r.run();
        a.new In(5, 6).r.run();
        a.new In().r.run();
        a.new In(1L).r.run();
        a.new In('a').r.run();
        In in = a.new In();
        in.m(7);
        in.r.run();
        Mid mid = a.new Mid();
        mid.new Deep(2).r.run();
        mid.new Deep().r.run();
    }
}
