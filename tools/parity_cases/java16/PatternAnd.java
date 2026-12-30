class PatternAnd {
    public static void main(String[] args) {
        Object o = "abc";
        if (o instanceof String s && s.length() == 3) System.out.println(s);
        if (!(o instanceof Integer i)) System.out.println("no");
    }
}
