class AnnotationSimple {
    @java.lang.annotation.Retention(java.lang.annotation.RetentionPolicy.RUNTIME) @interface A { int value() default 1; String s() default "d"; }
    @A(5) static class C { @Deprecated void m() { } }

    public static void main(String[] args) {
        A a = C.class.getAnnotation(A.class);
        System.out.println(a.value() + a.s());
    }
}
