import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;

class SigPolyVoidLambda {
    @FunctionalInterface
    interface ThrowingRunnable {
        void run() throws Throwable;
    }

    static Object ping() {
        System.out.println("ping");
        return null;
    }

    public static void main(String[] args) throws Throwable {
        MethodHandle mh = MethodHandles.lookup().findStatic(
            SigPolyVoidLambda.class,
            "ping",
            // Void expression lambdas emit ()Ljava/lang/Object; + pop for invokeExact().
            MethodType.methodType(Object.class)
        );
        ThrowingRunnable r = () -> mh.invokeExact();
        r.run();
    }
}
