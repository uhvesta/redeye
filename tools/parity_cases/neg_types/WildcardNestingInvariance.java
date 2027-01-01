import java.util.List;

class WildcardNestingInvariance {
    static class Box<T> {
        void copy(List<? extends T> src) { }
        void add(List<? super T> dst) { }
    }

    void test(Box<? extends Number> b1, Box<? super Number> b2, List<Number> nums) {
        b1.copy(nums);
        b2.add(nums);
    }
}
