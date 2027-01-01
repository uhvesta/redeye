class SwitchDefaultMiddle {
    enum Mode { A, B, C }

    static String intMidBreak(int x) {
        switch (x) {
            case 1: return "one";
            default: return "def";
            case 2: return "two";
        }
    }

    static String intMidFall(int x) {
        String s = "";
        switch (x) {
            case 1: s += "1";
            default: s += "d";
            case 2: s += "2"; break;
            case 3: s += "3";
        }
        return s;
    }

    static String defaultFirst(int x) {
        String s = "";
        switch (x) {
            default: s += "D";
            case 0: s += "0"; break;
            case 1: s += "1";
        }
        return s;
    }

    static String strMid(String v) {
        String s = "";
        switch (v) {
            case "x": s += "x"; break;
            default: s += "d";
            case "y": s += "y"; break;
            case "z": s += "z";
        }
        return s;
    }

    static String enumMid(Mode m) {
        String s = "";
        switch (m) {
            case A: s += "A"; break;
            default: s += "D";
            case B: s += "B"; break;
        }
        return s;
    }

    public static void main(String[] args) {
        for (int i = 0; i <= 3; i++) {
            System.out.print(intMidBreak(i) + "/" + intMidFall(i) + "/" + defaultFirst(i) + " ");
        }
        for (String v : new String[] { "x", "y", "z", "q" }) {
            System.out.print(strMid(v) + " ");
        }
        for (Mode m : Mode.values()) {
            System.out.print(enumMid(m) + " ");
        }
        System.out.println();
    }
}
