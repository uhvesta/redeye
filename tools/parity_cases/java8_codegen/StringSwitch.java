class StringSwitch {
    static int f(String s) {
        switch (s) {
            case "Aa": return 1;
            case "BB": return 2;
            case "AaAa": case "BBBB": return 3;
            case "AaBB": return 4;
            case "": return 5;
            case "x" + "y": return 6;
            default: return -1;
        }
    }
    static String g(String s) {
        String r = "";
        switch (s) {
            case "a": r += "a";
            case "b": r += "b"; break;
            default: r += "d";
            case "c": r += "c";
        }
        return r;
    }
    static void h(String s) {
        switch (s) { case "only": System.out.println("only"); }
        switch (s) { default: System.out.println("default"); }
        switch (s) { }
    }

    public static void main(String[] args) {
        for (String s : new String[] {"Aa", "BB", "AaAa", "BBBB", "AaBB", "BBAa", "", "xy", "zz"}) System.out.print(f(s) + " ");
        System.out.println();
        for (String s : new String[] {"a", "b", "c", "q"}) System.out.print(g(s) + " ");
        System.out.println();
        h("only"); h("other");
        try { f(null); } catch (NullPointerException e) { System.out.println("npe"); }
        for (String o : new String[] {"in", "out"})
            switch (o) { case "in": switch (o + o) { case "inin": System.out.println("nested"); break; } break; case "out": System.out.println("out"); }
    }
}
