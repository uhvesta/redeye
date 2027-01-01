import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

class SafeVarargsHeapPollution {
    static final class Holder<T> {
        final List<T> items;

        @SafeVarargs
        Holder(T... xs) {
            this.items = new ArrayList<T>(Arrays.asList(xs));
        }
    }

    @SafeVarargs
    static <T> T first(T... xs) {
        return xs.length == 0 ? null : xs[0];
    }

    @SafeVarargs
    static <T> List<T> flatten(List<? extends T>... lists) {
        List<T> out = new ArrayList<T>();
        for (List<? extends T> list : lists) {
            out.addAll(list);
        }
        return out;
    }

    @SafeVarargs
    final <T> int count(T... xs) {
        return xs.length;
    }

    @SafeVarargs
    private <T> String joinFirst(T... xs) {
        return xs.length == 0 ? "empty" : String.valueOf(xs[0]);
    }

    @SuppressWarnings({"unchecked", "rawtypes"})
    static String pollutedCall() {
        List[] raw = new List[] { Arrays.asList(Integer.valueOf(7)) };
        List<String> mixed = flatten((List<? extends String>[]) raw);
        try {
            return mixed.get(0);
        } catch (ClassCastException e) {
            return "cce";
        }
    }

    static <T> T erasePick(T a, T b) {
        return first(a, b);
    }

    static String erasePolluted() {
        try {
            Object[] box = new Object[] { Integer.valueOf(9) };
            String[] arr = eraseAs(box);
            return first(arr);
        } catch (ClassCastException e) {
            return "cce";
        }
    }

    @SuppressWarnings("unchecked")
    private static <T> T[] eraseAs(Object[] src) {
        return (T[]) src;
    }

    public static void main(String[] args) throws Exception {
        Holder<String> h = new Holder<String>("a", "b");
        SafeVarargsHeapPollution self = new SafeVarargsHeapPollution();
        List<String> flat = flatten(Arrays.asList("x"), Arrays.asList("y", "z"));
        System.out.println(h.items + " " + first("p", "q") + " " + flat + " " + self.count(1, 2, 3) + " " + self.joinFirst("j"));
        System.out.println(pollutedCall() + " " + erasePolluted() + " " + erasePick("m", "n"));

        Method fm = SafeVarargsHeapPollution.class.getDeclaredMethod("flatten", List[].class);
        Method pm = SafeVarargsHeapPollution.class.getDeclaredMethod("joinFirst", Object[].class);
        System.out.println(fm.isVarArgs() + " " + fm.isAnnotationPresent(SafeVarargs.class) + " " + pm.isVarArgs() + " " + pm.isAnnotationPresent(SafeVarargs.class));
    }
}
