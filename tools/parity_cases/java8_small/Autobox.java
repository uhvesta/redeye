class Autobox {
    public static void main(String[] args) {
        Integer a = 5;
        int b = a;
        Long c = 6L;
        long d = c + b;
        System.out.println(d);
        a++;
        System.out.println(a);
        Object o = 'c';
        System.out.println(o);
    }
}
