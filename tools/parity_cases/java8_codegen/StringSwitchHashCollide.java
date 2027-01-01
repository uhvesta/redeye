class StringSwitchHashCollide {
    static final String PREFIX = "k7z";

    static int pos4(String s) {
        switch (s) {
            case "AaFB": return 1;
            case "AaEa": return 2;
            case "BBFB": return 3;
            case "BBEa": return 4;
            case "FB": return 5;
            case "Ea": return 6;
            default: return -1;
        }
    }

    static int neg4(String s) {
        switch (s) {
            case PREFIX + "AaAa": return 10;
            case PREFIX + "AaBB": return 20;
            case "k7zBBAa": return 30;
            case "k7zBBBB": return 40;
            default: return 0;
        }
    }

    static String unicodeAndSurrogate(String s) {
        String out = "";
        switch (s) {
            case "\u03b1B": out += "g1"; break;
            case "\u03b2#": out += "g2"; break;
            case "\uD83D\uDE00": out += "s1-";
            case "\uD83C\uDE1F": out += "s2"; break;
            case "\u00ff\u0000": out += "z1"; break;
            case "\u00fe\u001f": out += "z2"; break;
            default: out += "none"; break;
        }
        return out;
    }

    public static void main(String[] args) {
        for (String s : new String[] { "AaFB", "AaEa", "BBFB", "BBEa", "FB", "Ea", "xx" }) {
            System.out.print(pos4(s) + " ");
        }
        for (String s : new String[] { "k7zAaAa", "k7zAaBB", "k7zBBAa", "k7zBBBB", "other" }) {
            System.out.print(neg4(s) + " ");
        }
        for (String s : new String[] { "\u03b1B", "\u03b2#", "\uD83D\uDE00", "\uD83C\uDE1F", "\u00ff\u0000", "\u00fe\u001f", "?" }) {
            System.out.print(unicodeAndSurrogate(s) + " ");
        }
        try {
            pos4(null);
            System.out.print("no-npe");
        } catch (NullPointerException e) {
            System.out.print("npe");
        }
        System.out.println();
    }
}
