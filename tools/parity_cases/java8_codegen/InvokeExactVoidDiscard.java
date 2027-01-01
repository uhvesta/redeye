import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;

class InvokeExactVoidDiscard {
    static int count;

    static void ping() {
        count++;
    }

    static void add(int v) {
        count += v;
    }

    static void call(MethodHandle mh) throws Throwable {
        mh.invokeExact();
    }

    static void callWithArg(MethodHandle mh, int v) throws Throwable {
        mh.invokeExact(v);
    }

    public static void main(String[] args) throws Throwable {
        MethodHandles.Lookup lookup = MethodHandles.lookup();
        MethodHandle pingMh = lookup.findStatic(
                InvokeExactVoidDiscard.class, "ping", MethodType.methodType(void.class));
        MethodHandle addMh = lookup.findStatic(
                InvokeExactVoidDiscard.class, "add", MethodType.methodType(void.class, int.class));
        call(pingMh);
        callWithArg(addMh, 5);
        pingMh.invokeExact();
        System.out.println(count);
    }
}
