public class CrossParentAbstractVsConcreteAmbig {
    interface FunA {
        void run();
    }

    interface FunB {
        void run();
    }

    interface AbsP {
        void take(FunB f);
    }

    static class ConcP {
        public void take(FunA f) {
        }
    }

    static abstract class Both extends ConcP implements AbsP {
    }

    static void call(Both b) {
        b.take(() -> { });
    }
}
