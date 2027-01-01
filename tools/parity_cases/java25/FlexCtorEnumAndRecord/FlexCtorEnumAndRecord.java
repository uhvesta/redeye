class FlexCtorEnumAndRecord {
    enum Level {
        LOW(1),
        HIGH(3);

        final int score;
        final String tag;

        Level(int base) {
            if (base <= 0) {
                throw new IllegalArgumentException("base");
            }
            int scaled = base * 10;
            this(scaled, "L" + base);
        }

        Level(int score, String tag) {
            this.score = score;
            this.tag = tag;
        }
    }

    record Span(int start, int end) {
        Span(int start, String lengthText) {
            if (lengthText == null || lengthText.isEmpty()) {
                throw new IllegalArgumentException("length");
            }
            int length = Integer.parseInt(lengthText);
            if (length < 0) {
                throw new IllegalArgumentException("negative");
            }
            this(start, start + length);
        }
    }

    public static void main(String[] args) {
        for (Level level : Level.values()) {
            System.out.println(level.name() + ":" + level.score + ":" + level.tag);
        }
        Span s = new Span(4, "6");
        System.out.println("span:" + s.start() + ":" + s.end());
        try {
            new Span(1, "-2");
        } catch (IllegalArgumentException e) {
            System.out.println("err:" + e.getMessage());
        }
    }
}
