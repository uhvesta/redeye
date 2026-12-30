class T {
    void f(Integer i, String s) {
        Object ok = (Object) i;
        String t = (String) i;
        boolean b = s instanceof Integer;
    }
}
