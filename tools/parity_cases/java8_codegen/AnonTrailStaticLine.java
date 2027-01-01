public class AnonTrailStaticLine {
    public static class Maps {
        public static final Object FIRST = new Object() {{
            toString();
        }};
        public static final Object SECOND = new Object() {{
            toString();
        }};
    }

    public static final Object ALIASES = new Object() {{
        toString();
    }};
}
