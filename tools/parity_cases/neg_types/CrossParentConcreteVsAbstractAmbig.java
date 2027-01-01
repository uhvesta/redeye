public class CrossParentConcreteVsAbstractAmbig {
    interface FunA {
        void run();
    }

    interface FunB {
        void run();
    }

    static class ConcP {
        public void take(FunA f) {
        }
    }

    interface AbsP {
        void take(FunB f);
    }

    static abstract class Both extends ConcP implements AbsP {
    }

    static void call(Both b) {
        b.take(() -> { });
    }
}
