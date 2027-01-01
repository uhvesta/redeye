class YieldLabelCompound {
    static int compute(int yield) {
        yield += 4;
        yield -= 1;
        yield <<= 2;
        yield >>= 1;
        yield >>>= 1;
        int acc = 0;
        yield:
        while (acc < yield) {
            acc++;
            if (acc == 3) {
                break yield;
            }
        }
        return switch (acc) {
            case 3 -> {
                yield acc + yield;
            }
            default -> {
                yield -1;
            }
        };
    }

    public static void main(String[] args) {
        System.out.println(compute(2));
    }
}
