class StreamChain {
    public static void main(String[] args) {
        System.out.println(java.util.stream.Stream.of("b", "a", "cc").filter(s -> s.length() == 1).sorted().collect(java.util.stream.Collectors.toList()));
    }
}
