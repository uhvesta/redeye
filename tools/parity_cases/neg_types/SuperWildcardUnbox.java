import java.util.List;

class SuperWildcardUnbox {
    static int unboxSuperInteger(List<? super Integer> list) {
        int x = list.get(0);
        return x;
    }
}
