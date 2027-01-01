import pkg.Color;

class QualEnumMultiLabel {
    static String onEnum(Color c) {
        return switch (c) {
            case Color.RED, Color.GREEN -> "rg";
            case Color.BLUE -> "b";
            case Color.AMBER -> "a";
        };
    }

    static String onEnumGuarded(Color c, boolean special) {
        return switch (c) {
            case Color.RED, Color.GREEN -> "rg";
            case Color x when x == Color.BLUE && special -> "b-special";
            case Color.BLUE -> "b";
            case Color.AMBER -> "a";
        };
    }

    static String onObject(Object o, boolean special) {
        return switch (o) {
            case Color.RED, Color.AMBER -> "warm";
            case Color x when x == Color.GREEN && special -> "g-special";
            case Color.GREEN -> "g";
            case Color.BLUE -> "b";
            default -> "other";
        };
    }

    public static void main(String[] args) {
        System.out.println(onEnum(Color.RED));
        System.out.println(onEnum(Color.GREEN));
        System.out.println(onEnum(Color.BLUE));
        System.out.println(onEnum(Color.AMBER));
        System.out.println(onEnumGuarded(Color.BLUE, true));
        System.out.println(onEnumGuarded(Color.BLUE, false));
        System.out.println(onEnumGuarded(Color.RED, true));
        System.out.println(onObject(Color.AMBER, false));
        System.out.println(onObject(Color.GREEN, true));
        System.out.println(onObject(Color.GREEN, false));
        System.out.println(onObject(Color.BLUE, false));
        System.out.println(onObject("none", false));
    }
}
