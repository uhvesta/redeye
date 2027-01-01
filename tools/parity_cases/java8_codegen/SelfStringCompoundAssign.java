class SelfStringCompoundAssign {
    String s = "a";
    int calls;

    SelfStringCompoundAssign self() {
        calls++;
        return this;
    }

    void run() {
        s += s;
        s += "(" + s + ")";
        self().s += self().s;
    }

    public static void main(String[] args) {
        SelfStringCompoundAssign x = new SelfStringCompoundAssign();
        x.run();
        System.out.println(x.s + ":" + x.calls);
    }
}
