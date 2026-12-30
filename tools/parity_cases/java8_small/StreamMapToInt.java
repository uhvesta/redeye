class StreamMapToInt {
    public static void main(String[] args) {
        System.out.println(java.util.Arrays.asList("a", "bb").stream().mapToInt(String::length).sum());
    }
}
