package test;

import java.util.Iterator;

interface CustomIter<T> extends Iterator<T> {}

interface CustomTraversable<T> extends Iterable<T> {
    @Override
    CustomIter<T> iterator();
}

interface TagMarker {}

public class ForEachCovariantIterator {
    static <T, C extends CustomTraversable<T>> int countTypeVar(C xs) {
        int n = 0;
        for (T x : xs) {
            if (x != null) n++;
        }
        return n;
    }

    static <T, C extends TagMarker & CustomTraversable<T>> int countIntersection(C xs) {
        int n = 0;
        for (T x : xs) {
            if (x != null) n++;
        }
        return n;
    }

    static int countWildcard(CustomTraversable<? extends String> xs) {
        int n = 0;
        for (String x : xs) {
            n += x.length();
        }
        return n;
    }

    @SuppressWarnings("rawtypes")
    static int countRaw(CustomTraversable xs) {
        int n = 0;
        for (Object x : xs) {
            if (x != null) n++;
        }
        return n;
    }
}
