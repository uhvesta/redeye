import static org.junit.platform.engine.discovery.DiscoverySelectors.selectClass;

import java.util.*;
import org.junit.platform.engine.*;
import org.junit.platform.launcher.*;
import org.junit.platform.launcher.core.*;

/** JUnit Platform classes, through the launcher API. -Doss.engines and -Doss.excludeTags take comma lists. */
final class OssPlatform implements OssTestRunner.Driver {
  final Launcher launcher = LauncherFactory.create();

  @Override public void run(Class<?> c, Set<String> skips) {
    LauncherDiscoveryRequestBuilder b = LauncherDiscoveryRequestBuilder.request().selectors(selectClass(c));
    String engines = System.getProperty("oss.engines"), tags = System.getProperty("oss.excludeTags");
    if (engines != null) b.filters(EngineFilter.includeEngines(engines.split(",")));
    if (tags != null) b.filters(TagFilter.excludeTags(tags.split(",")));
    if (!skips.isEmpty()) {
      b.filters((PostDiscoveryFilter) d -> {
        String id = id(d.getUniqueId().toString());
        for (String s : skips) if (s.equals(id) || s.startsWith(id + "/") && !d.getType().equals(TestDescriptor.Type.CONTAINER)) return FilterResult.excluded("hung");
        for (String s : skips) if (s.startsWith(id + "/") && s.indexOf('/', id.length() + 1) < 0 && s.contains("invocation:")) return FilterResult.excluded("hung");
        return FilterResult.included("");
      });
    }
    launcher.execute(b.build(), new TestExecutionListener() {
      TestPlan plan;

      @Override public void testPlanExecutionStarted(TestPlan p) {
        plan = p;
      }

      @Override public void executionStarted(TestIdentifier t) {
        if (t.isTest()) OssTestRunner.started(id(t.getUniqueId()));
      }

      @Override public void executionSkipped(TestIdentifier t, String reason) {
        if (t.isTest()) OssTestRunner.emit("I", id(t.getUniqueId()));
        else {
          // A disabled container: count its tests, or the container itself if its tests are not known yet.
          int n = 0;
          for (TestIdentifier d : plan.getDescendants(t)) if (d.isTest()) { n++; OssTestRunner.emit("I", id(d.getUniqueId())); }
          if (n == 0) OssTestRunner.emit("I", id(t.getUniqueId()));
        }
      }

      @Override public void executionFinished(TestIdentifier t, TestExecutionResult r) {
        String id = id(t.getUniqueId());
        Throwable why = r.getThrowable().orElse(null);
        switch (r.getStatus()) {
          case SUCCESSFUL: if (t.isTest()) OssTestRunner.ended("P", id, null); break;
          case ABORTED: if (t.isTest()) OssTestRunner.ended("A", id, why); else OssTestRunner.emit("I", id); break;
          case FAILED:
            if (why == null) why = new AssertionError("failed without a throwable");
            if (t.isTest()) OssTestRunner.ended("F", id, why); else OssTestRunner.container(id, why);
        }
      }
    });
  }

  /** The unique id without its engine segment and without the run class. */
  static String id(String u) {
    int i = u.indexOf("/[");
    if (i >= 0) u = u.substring(i + 1);
    if (u.startsWith("[class:")) {
      int j = u.indexOf("]/[");
      u = j < 0 ? "<class>" : u.substring(j + 2);
    }
    return OssTestRunner.norm(u);
  }
}
