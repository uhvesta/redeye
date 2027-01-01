import java.util.Collections;
import java.util.List;

public class StaticInGenericMref {
    static class Box<T> {
        static <U> U id(U u) {
            return u;
        }

        static List<String> make() {
            return Collections.singletonList("ok");
        }

        T echo(T value) {
            return value;
        }
    }

    interface StrFn {
        String apply(String s);
    }

    interface ListStrFn {
        List<String> get();
    }

    public static void main(String[] args) {
        StrFn idRef = Box::id;
        ListStrFn makeRef = Box::make;
        String directId = Box.id("hi");
        String directItem = Box.make().get(0);
        String refId = idRef.apply(directId);
        String refItem = makeRef.get().get(0);
        Box<String> typed = new Box<String>();
        String inst = typed.echo("t");
        System.out.println(refId + ":" + refItem + ":" + directItem + ":" + inst);
    }
}
