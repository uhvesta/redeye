class SwitchExprStringCollide {
    static int collidePos(String s) {
        return switch (s) {
            case "AaFB", "BBFB" -> 1;
            default -> -1;
            case "AaEa" -> 2;
            case "BBEa" -> 3;
            case "" -> 0;
            case "boom" -> throw new IllegalStateException("b");
        };
    }

    static int collideNeg(String s) {
        return switch (s) {
            case "k7zAaAa": yield 10;
            case "k7zAaBB": yield 20;
            default: yield -10;
            case "k7zBBAa":
            case "k7zBBBB": yield 30;
        };
    }

    public static void main(String[] args) {
        for (String s : new String[] { "AaFB", "BBFB", "AaEa", "BBEa", "", "other" }) {
            System.out.print(collidePos(s) + " ");
        }
        try {
            collidePos("boom");
            System.out.print("no-ex ");
        } catch (IllegalStateException e) {
            System.out.print(e.getMessage() + " ");
        }
        for (String s : new String[] { "k7zAaAa", "k7zAaBB", "k7zBBAa", "k7zBBBB", "none" }) {
            System.out.print(collideNeg(s) + " ");
        }
        System.out.println();
    }
}
