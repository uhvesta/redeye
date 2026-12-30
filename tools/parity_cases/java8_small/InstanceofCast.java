class InstanceofCast {
    public static void main(String[] args) {
        Object o = "str";
        if (o instanceof String) System.out.println(((String) o).length());
        System.out.println(o instanceof Integer);
    }
}
