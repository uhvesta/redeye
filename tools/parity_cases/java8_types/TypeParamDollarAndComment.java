class TypeParamDollarAndComment<$T, T$1 /* second param */> {
    private final $T first;
    private final T$1 second;

    TypeParamDollarAndComment($T first, T$1 second) {
        this.first = first;
        this.second = second;
    }

    static <$U /* inline */, U$1
            // line comment inside tparams
            extends CharSequence> String pair($U a, U$1 b) {
        return a + ":" + b;
    }

    String describe() {
        return first + "/" + second;
    }

    public static void main(String[] args) {
        TypeParamDollarAndComment<String, Integer> x =
                new TypeParamDollarAndComment<>("ok", 42);
        System.out.println(x.describe());
        System.out.println(pair(1, "two"));
    }
}
