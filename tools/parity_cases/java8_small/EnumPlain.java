class EnumPlain {
    enum E { A, B }

    public static void main(String[] args) {
        for (E e : E.values()) System.out.println(e.ordinal() + e.name());
        System.out.println(E.valueOf("B"));
    }
}
