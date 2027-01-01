import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;

class AnnotatedTrailingArrayDims {
    @Retention(RetentionPolicy.RUNTIME)
    @Target(ElementType.TYPE_USE)
    @interface A {}

    static int sumAll(int[][] grid) {
        int a @A [] = new int[2];
        a[0] = 1;
        a[1] = 2;
        int b @A [];
        b = new int[] { 3, 4 };
        int c[] @A [] = new int[][] { { 5, 6 } };
        int d = 7, e @A [] = new int[] { 8 };
        int total = a[0] + a[1] + b[0] + b[1] + c[0][0] + c[0][1] + d + e[0];
        for (int row @A [] : grid) {
            for (int v : row) {
                total += v;
            }
        }
        return total;
    }

    public static void main(String[] args) {
        System.out.println(sumAll(new int[][] { { 9, 10 }, { 11 } }));
    }
}
