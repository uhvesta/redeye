public class CrossParentConcreteOverridesAbstract {
    interface Fun {
        void run();
    }

    static class ConcP {
        public void take(Fun f) {
            f.run();
        }
    }

    interface AbsP {
        void take(Fun f);
    }

    static class Child1 extends ConcP implements AbsP {
    }

    interface AbsP2 {
        void take(Fun f);
    }

    static class ConcP2 {
        public void take(Fun f) {
            f.run();
        }
    }

    static class Child2 extends ConcP2 implements AbsP2 {
    }

    public static void main(String[] args) {
        final int[] count = {0};
        new Child1().take(() -> count[0]++);
        new Child2().take(() -> count[0] += 10);
        System.out.println(count[0]);
    }
}
