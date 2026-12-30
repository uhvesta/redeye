class InterfaceConst {
    interface I { int K = 5; String S = "s"; Object O = new Object(); }

    public static void main(String[] args) {
        System.out.println(I.K + I.S + (I.O != null));
    }
}
