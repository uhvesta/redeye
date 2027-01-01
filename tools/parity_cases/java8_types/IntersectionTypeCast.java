class IntersectionTypeCast {
    interface A {
        String a();
    }

    interface B {
        String b();
    }

    interface C {
        String c();
    }

    static class AB implements A, B {
        public String a() {
            return "A";
        }

        public String b() {
            return "B";
        }
    }

    static class ABC implements A, B, C {
        public String a() {
            return "A";
        }

        public String b() {
            return "B";
        }

        public String c() {
            return "C";
        }
    }

    static <T extends A & B> String castToC(T t) {
        C c = (C) t;
        return c.c();
    }

    @SuppressWarnings("unchecked")
    static <T extends A & B> String castIntersection(Object o) {
        T t = (T) (A & B) o;
        return t.a() + t.b();
    }

    static String lub(boolean flag) {
        A x = flag ? new AB() : new ABC();
        return x.a();
    }

    public static void main(String[] args) {
        System.out.println(castToC(new ABC()));
        System.out.println(castIntersection(new AB()));
        System.out.println(castIntersection(new ABC()));
        System.out.println(lub(true) + lub(false));
        try {
            castToC(new AB());
            System.out.println("NO_CCE");
        } catch (ClassCastException e) {
            System.out.println("CCE");
        }
    }
}
