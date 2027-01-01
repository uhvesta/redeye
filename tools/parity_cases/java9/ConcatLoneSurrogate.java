class ConcatLoneSurrogate {
    static String addHigh(String s) {
        return s + '\uD800';
    }

    static String addLow(String s) {
        return s + '\uDFFF';
    }

    static String onlyHigh() {
        return "" + '\uD800';
    }

    public static void main(String[] args) {
        String a = addHigh("x");
        String b = addLow("y");
        String c = onlyHigh();
        System.out.println((int) a.charAt(1) + " " + (int) b.charAt(1) + " " + (int) c.charAt(0) + " " + a.length());
    }
}
