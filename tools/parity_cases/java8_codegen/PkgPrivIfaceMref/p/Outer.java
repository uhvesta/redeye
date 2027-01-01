package p;

public class Outer {
    interface NestedBlueprint {
        String tag();
    }

    public interface PubNested extends NestedBlueprint {
        int id();
    }

    public static PubNested make(final String t, final int i) {
        return new PubNested() {
            @Override
            public String tag() {
                return t;
            }

            @Override
            public int id() {
                return i;
            }
        };
    }
}
