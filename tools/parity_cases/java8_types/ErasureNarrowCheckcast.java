import java.util.ArrayList;
import java.util.List;

class ErasureNarrowCheckcast {
    @SuppressWarnings({"rawtypes", "unchecked"})
    static String trigger() {
        List raw = new ArrayList();
        raw.add(new StringBuilder("not a String"));
        List<String> ls = raw;
        try {
            CharSequence cs = ls.get(0);
            return "NO_CCE:" + cs;
        } catch (ClassCastException e) {
            return "CCE";
        }
    }

    @SuppressWarnings({"rawtypes", "unchecked"})
    static String validPath() {
        List raw = new ArrayList();
        raw.add("hello");
        List<String> ls = raw;
        CharSequence cs = ls.get(0);
        return cs.toString();
    }

    public static void main(String[] args) {
        System.out.println(trigger());
        System.out.println(validPath());
    }
}
