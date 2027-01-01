import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;

class SigPolyVoidLambda {
    @FunctionalInterface
    interface ThrowingRunnable {
        void run() throws Throwable;
    }

    static void ping() {
        System.out.println("ping");
    }

    public static void main(String[] args) throws Throwable {
        MethodHandle mh = MethodHandles.lookup().findStatic(
            SigPolyVoidLambda.class,
            "ping",
            MethodType.methodType(void.class)
        );
        ThrowingRunnable r = () -> mh.invokeExact();
        r.run();
    }
}
