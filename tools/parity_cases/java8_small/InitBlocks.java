class InitBlocks {
    static int s;
    int i;
    static { s = 3; }
    { i = 4; }
    InitBlocks() { i++; }

    public static void main(String[] args) {
        System.out.println(s + new InitBlocks().i);
    }
}
