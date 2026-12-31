package test;

import java.lang.invoke.MethodHandles;
import java.lang.invoke.VarHandle;

public class VarHandleGenericDedup<E> {
    static final VarHandle ITEM;
    static {
        try {
            ITEM = MethodHandles.lookup().findVarHandle(Node.class, "item", Object.class);
        } catch (ReflectiveOperationException e) {
            throw new ExceptionInInitializerError(e);
        }
    }

    static class Node<E> {
        volatile E item;
    }

    @SuppressWarnings("rawtypes")
    boolean clearRaw(Object o) {
        Node n = (Node) o;
        return ITEM.compareAndSet(n, n.item, null);
    }

    boolean clearGeneric1(Node<E> n, E e) {
        return ITEM.compareAndSet(n, e, null);
    }

    boolean clearGeneric2(Node<E> n, E e) {
        return ITEM.compareAndSet(n, e, null);
    }
}
