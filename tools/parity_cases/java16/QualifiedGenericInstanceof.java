class QualifiedGenericInstanceof {
    static class Base<A, B, C> {}

    static class Outer<A> {
        class Inner<B, C> extends Base<A, B, C> {
            final A a;
            final B b;
            final C c;

            Inner(A a, B b, C c) {
                this.a = a;
                this.b = b;
                this.c = c;
            }
        }
    }

    static String checkConcrete(Base<String, Integer, Long> o) {
        if (o instanceof Outer<String>.Inner<Integer, Long> x) {
            return x.a + ":" + x.b + ":" + x.c;
        }
        return "no";
    }

    static boolean checkWildcard(Object o) {
        if (o instanceof Outer<?>.Inner<?, ?> x) {
            return x.a != null && x.b != null && x.c != null;
        }
        return false;
    }

    public static void main(String[] args) {
        Outer<String> outer = new Outer<String>();
        Outer<String>.Inner<Integer, Long> inner = outer.new Inner<Integer, Long>("hi", 2, 3L);
        System.out.println(checkConcrete(inner));
        System.out.println(checkConcrete(new Base<String, Integer, Long>()));
        System.out.println(checkWildcard(inner) + " " + checkWildcard("nope"));
    }
}
