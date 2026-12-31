import java.util.List;

public class LabeledLoopBreakIf {
    int labeledInIf(boolean a, List<String> xs, List<String> ys) {
        int r = 0;
        if (a) {
            out: for (String x : xs) {
                for (String y : ys) {
                    if (y != null) {
                        r = x.length();
                        break out;
                    }
                }
            }
        } else {
            r = -1;
        }
        return r;
    }

    int unlabeledInIf(boolean a, List<String> xs) {
        int r = 0;
        if (a) {
            for (String x : xs) {
                if (x != null) {
                    r = x.length();
                    break;
                }
            }
        } else {
            r = -1;
        }
        return r;
    }
}
