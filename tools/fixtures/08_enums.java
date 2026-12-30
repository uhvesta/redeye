enum Color {
    RED(1),
    GREEN(2),
    BLUE(3);

    private final int code;

    Color(int code) {
        this.code = code;
    }

    int code() {
        return code;
    }
}

class Main {
    public static void main(String[] args) {
        for (Color c : Color.values()) {
            System.out.println(c.name() + ":" + c.ordinal() + ":" + c.code());
        }
        Color g = Color.valueOf("GREEN");
        System.out.println("valueOf:" + g + ":" + (g == Color.GREEN));
    }
}
