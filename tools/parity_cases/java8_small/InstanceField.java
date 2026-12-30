class InstanceField {
    int a = 3;
    double d;

    public static void main(String[] args) {
        InstanceField t = new InstanceField();
        t.a = 7;
        t.d = 1.5;
        System.out.println(t.a);
        System.out.println(t.d);
    }
}
