import java.util.Arrays;
import java.util.function.Function;
import java.util.function.Supplier;

class ArrayCloneMethodRef {
    public static void main(String[] args) {
        int[] src = { 1, 2, 3 };
        Function<int[], int[]> unbound = int[]::clone;
        Supplier<int[]> bound = src::clone;
        int[] c1 = unbound.apply(src);
        int[] c2 = bound.get();
        c1[0] = 9;
        c2[1] = 8;
        System.out.println(Arrays.toString(src) + " " + Arrays.toString(c1) + " " + Arrays.toString(c2));
    }
}
