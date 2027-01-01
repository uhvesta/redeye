import java.util.Collections;
import java.util.List;

class SuperWildcardCast {
    static short castToShort(List<? super Integer> list) {
        return (short) list.get(0);
    }

    static Integer castToInteger(List<? super String> list) {
        return (Integer) list.get(0);
    }

    public static void main(String[] args) {
        List<Object> shorts = Collections.singletonList(Short.valueOf((short) 7));
        System.out.println(castToShort(shorts));

        List<Object> ints = Collections.singletonList(Integer.valueOf(42));
        System.out.println(castToInteger(ints));

        try {
            castToShort(ints);
            System.out.println("NO_CCE");
        } catch (ClassCastException e) {
            System.out.println("CCE");
        }
    }
}
