class ConstString {
    static final String A = "a" + 1;
    static final int N = 2 * 3;

    public static void main(String[] args) {
        System.out.println(A == "a1");
        switch (6) { case N: System.out.println("folded"); }
    }
}
