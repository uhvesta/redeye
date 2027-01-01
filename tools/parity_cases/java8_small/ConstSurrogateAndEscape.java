class ConstSurrogateAndEscape {
    static final String LONE_HI = "\ud800";
    static final String LONE_LO = "\udc00";
    static final String PAIR_CONCAT = "\ud800" + "\udc00";
    static final String CHAR_SURR = '\ud800' + "";
    static final String ESC_BS_N = "\u005c\n";
    static final String ESC_NL = "\u005cn";

    static String dump(String s) {
        StringBuilder sb = new StringBuilder();
        sb.append(s.length()).append(':');
        for (int i = 0; i < s.length(); i++) {
            if (i > 0) sb.append(',');
            sb.append((int) s.charAt(i));
        }
        return sb.toString();
    }

    public static void main(String[] args) {
        System.out.println(dump(LONE_HI) + " " + dump(LONE_LO) + " " + dump(PAIR_CONCAT));
        System.out.println(PAIR_CONCAT.equals("\ud800\udc00") + " " + PAIR_CONCAT.codePointAt(0) + " " + CHAR_SURR.equals(LONE_HI));
        System.out.println(dump(ESC_BS_N) + " " + dump(ESC_NL));
    }
}
