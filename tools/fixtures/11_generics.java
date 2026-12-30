class Box<T> {
    private T value;

    Box(T value) {
        this.value = value;
    }

    T get() {
        return value;
    }

    void set(T value) {
        this.value = value;
    }
}

class IntBox extends Box<Integer> {
    IntBox(Integer value) {
        super(value);
    }

    @Override
    Integer get() {
        return super.get() + 1;
    }
}

class Main {
    static <T extends Comparable<T>> T maxOf(T a, T b) {
        return a.compareTo(b) >= 0 ? a : b;
    }

    public static void main(String[] args) {
        Box<String> sb = new Box<>("hello");
        System.out.println("box:" + sb.get());

        Box<Integer> ib = new IntBox(41);
        System.out.println("bridge:" + ib.get());

        System.out.println("maxInt:" + maxOf(12, 34));
        System.out.println("maxStr:" + maxOf("pear", "apple"));
    }
}
