class MultiBoundTyVarBadCast {
    interface I {}

    <T extends String & I> void f(T t) {
        Integer x = (Integer) t;
    }
}
