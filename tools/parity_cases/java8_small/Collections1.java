class Collections1 {
    public static void main(String[] args) {
        java.util.List<String> l = new java.util.ArrayList<>();
        l.add("b");
        l.add(0, "a");
        System.out.println(l);
        String s = l.get(1);
        System.out.println(s);
    }
}
