package test;

import java.lang.invoke.MethodHandle;
import java.lang.invoke.VarHandle;
import java.nio.ByteOrder;
import java.util.List;

public class PolyCallDescriptorKey<E> {
    // MethodHandle.invokeExact with Class<int[]>, Class<long[]>, Class<short[]> and ByteOrder
    // should collapse to a single Methodref with erased Class parameter.
    static VarHandle mhClassInt(MethodHandle mh, ByteOrder order) throws Throwable {
        return (VarHandle) mh.invokeExact(int[].class, order);
    }

    static VarHandle mhClassLong(MethodHandle mh, ByteOrder order) throws Throwable {
        return (VarHandle) mh.invokeExact(long[].class, order);
    }

    static VarHandle mhClassShort(MethodHandle mh, ByteOrder order) throws Throwable {
        return (VarHandle) mh.invokeExact(short[].class, order);
    }

    // MethodHandle.invokeExact with List<String>, List<Integer>, and raw List
    // should collapse to a single Methodref with erased List parameter.
    static void mhListString(MethodHandle mh, List<String> list) throws Throwable {
        mh.invokeExact(list);
    }

    static void mhListInteger(MethodHandle mh, List<Integer> list) throws Throwable {
        mh.invokeExact(list);
    }

    @SuppressWarnings("rawtypes")
    static void mhListRaw(MethodHandle mh, List list) throws Throwable {
        mh.invokeExact(list);
    }

    // MethodHandle.invokeExact with type parameter E vs Object
    // should emit distinct Methodrefs.
    void mhTypeVar(MethodHandle mh, E e) throws Throwable {
        mh.invokeExact(e);
    }

    void mhObject(MethodHandle mh, Object o) throws Throwable {
        mh.invokeExact(o);
    }

    // VarHandle.set with Class<int[]>, Class<long[]>, and raw Class
    // should collapse to a single Methodref with erased Class parameter.
    static void vhClassInt(VarHandle vh, Class<int[]> c) {
        vh.set(c);
    }

    static void vhClassLong(VarHandle vh, Class<long[]> c) {
        vh.set(c);
    }

    @SuppressWarnings("rawtypes")
    static void vhClassRaw(VarHandle vh, Class c) {
        vh.set(c);
    }

    // VarHandle.set with List<String>, List<Integer>, and raw List
    // should collapse to a single Methodref with erased List parameter.
    static void vhListString(VarHandle vh, List<String> list) {
        vh.set(list);
    }

    static void vhListInteger(VarHandle vh, List<Integer> list) {
        vh.set(list);
    }

    @SuppressWarnings("rawtypes")
    static void vhListRaw(VarHandle vh, List list) {
        vh.set(list);
    }

    // VarHandle.set with type parameter E vs Object
    // should emit distinct Methodrefs.
    void vhTypeVar(VarHandle vh, E e) {
        vh.set(e);
    }

    void vhObject(VarHandle vh, Object o) {
        vh.set(o);
    }

    // VarHandle.set with E[] vs Object[] vs String[]
    // should emit distinct Methodrefs for E[] vs Object[] (and String[]).
    void vhTypeVarArray(VarHandle vh, E[] a) {
        vh.set(a);
    }

    void vhObjectArray(VarHandle vh, Object[] a) {
        vh.set(a);
    }

    void vhStringArray(VarHandle vh, String[] a) {
        vh.set(a);
    }
}
