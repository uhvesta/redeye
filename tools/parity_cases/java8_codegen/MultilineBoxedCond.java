public class MultilineBoxedCond {
    Boolean a;
    Boolean b;

    int check(MultilineBoxedCond p) {
        if (p != null) {
            if (p.a != null && p.a
                && p.b != null && p.b) {
                return 1;
            }
            return 2;
        }
        return 0;
    }
}
