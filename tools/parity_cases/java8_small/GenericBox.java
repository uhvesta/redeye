class GenericBox {
    static class Box<T> { T v; Box(T v) { this.v = v; } T get() { return v; } }

    public static void main(String[] args) {
        Box<String> b = new Box<>("abc");
        System.out.println(b.get().length());
        System.out.println(b.v.length());
    }
}
