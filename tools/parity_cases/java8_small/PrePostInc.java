class PrePostInc {
    int f = 1;
    static int s = 1;

    public static void main(String[] args) {
        int i = 1;
        System.out.println(i++ + ++i);
        PrePostInc t = new PrePostInc();
        System.out.println(t.f++ + ++t.f);
        System.out.println(s-- - --s);
    }
}
