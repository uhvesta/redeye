class PrivateIfaceSmall {
    interface I { private int p() { return 4; } default int f() { return p(); } }

    public static void main(String[] args) {
        System.out.println(new I() { }.f());
    }
}
