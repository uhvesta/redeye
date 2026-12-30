import java.util.*;
import org.junit.runner.*;
import org.junit.runner.manipulation.*;
import org.junit.runner.notification.*;

/** JUnit 4 and JUnit 3 classes, through the JUnit 4 runners. */
final class OssJUnit4 implements OssTestRunner.Driver {
  @Override public void run(Class<?> c, Set<String> skips) throws Throwable {
    String suffix = "(" + c.getName() + ")";
    Runner r = Request.aClass(c).getRunner();
    if (!skips.isEmpty()) {
      try {
        new Filter() {
          @Override public boolean shouldRun(Description d) {
            return !d.isTest() || !skips.contains(name(d, suffix));
          }

          @Override public String describe() {
            return "skip hung tests";
          }
        }.apply(r);
      } catch (NoTestsRemainException e) {
        return;
      }
    }
    RunNotifier n = new RunNotifier();
    n.addListener(new RunListener() {
      final Map<String, Integer> seen = new HashMap<>();
      String cur;
      String kind;
      Throwable why;

      @Override public void testStarted(Description d) {
        cur = unique(name(d, suffix));
        kind = "P";
        why = null;
        OssTestRunner.started(cur);
      }

      @Override public void testFailure(Failure f) {
        if (cur == null) {
          OssTestRunner.container(name(f.getDescription(), suffix), f.getException());
        } else {
          if (!kind.equals("F")) why = f.getException();
          kind = "F";
        }
      }

      @Override public void testAssumptionFailure(Failure f) {
        if (cur == null) {
          OssTestRunner.emit("A", name(f.getDescription(), suffix), "0", OssTestRunner.ref(f.getException()));
        } else if (kind.equals("P")) {
          kind = "A";
          why = f.getException();
        }
      }

      @Override public void testFinished(Description d) {
        OssTestRunner.ended(kind, cur, why);
        cur = null;
      }

      @Override public void testIgnored(Description d) {
        OssTestRunner.emit("I", unique(name(d, suffix)));
      }

      String unique(String s) {
        int k = seen.merge(s, 1, Integer::sum);
        return k == 1 ? s : s + "~" + k;
      }
    });
    try {
      r.run(n);
    } catch (StoppedByUserException e) {
      // not used
    }
  }

  static String name(Description d, String suffix) {
    String s = d.getDisplayName();
    return OssTestRunner.norm(s.endsWith(suffix) ? s.substring(0, s.length() - suffix.length()) : s);
  }
}
