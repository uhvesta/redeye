class ConcatObjects {
    public static void main(String[] args) {
        Object o = new StringBuilder("sb");
        System.out.println("x" + o + new int[0].length);
        String s = "";
        s += o;
        s += 1;
        System.out.println(s);
    }
}
