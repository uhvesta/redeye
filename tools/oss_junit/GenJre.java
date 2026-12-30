import gg.jte.*;
import gg.jte.output.FileOutput;
import gg.jte.resolve.DirectoryCodeResolver;
import java.nio.file.*;
import java.util.*;
import java.util.stream.*;
import junitbuild.generator.model.JRE;

/** GenJre TEMPLATES OUT TMP JRE_YAML LICENSE_HEADER PREFIX MAX_VERSION: what junit-framework's GenerateJreRelatedSourceCode task does. */
public final class GenJre {
  public static void main(String[] a) throws Exception {
    Path dir = Path.of(a[0]), out = Path.of(a[1]);
    List<JRE> jres = new ArrayList<>();
    for (String l : Files.readAllLines(Path.of(a[3]))) {
      l = l.trim();
      if (l.startsWith("- version:")) jres.add(new JRE(Integer.parseInt(l.substring(10).trim()), null));
      else if (l.startsWith("since:")) jres.add(new JRE(jres.remove(jres.size() - 1).getVersion(), l.substring(6).trim().replace("'", "")));
    }
    String prefix = a[5];
    int max = Integer.parseInt(a[6]);
    if (max > 0) jres.removeIf(j -> j.getVersion() > max);
    List<JRE> sup = jres.stream().filter(j -> j.getVersion() >= 17).collect(Collectors.toList());
    Map<String, Object> p = new HashMap<>();
    if (!prefix.isEmpty()) p.put("classNamePrefix", prefix);
    p.put("minRuntimeVersion", 17);
    p.put("allJres", jres);
    p.put("supportedJres", sup);
    p.put("supportedJresSortedByStringValue", sup.stream().sorted(Comparator.comparing(j -> "" + j.getVersion())).collect(Collectors.toList()));
    p.put("licenseHeader", Files.readString(Path.of(a[4])).stripTrailing().replace("$YEAR", "2026") + "\n");
    TemplateEngine e = TemplateEngine.create(new DirectoryCodeResolver(dir), Path.of(a[2]), ContentType.Plain, GenJre.class.getClassLoader());
    List<Path> ts;
    try (Stream<Path> s = Files.walk(dir)) {
      ts = s.filter(f -> f.toString().endsWith(".jte")).collect(Collectors.toList());
    }
    for (Path t : ts) {
      String rel = dir.relativize(t).toString();
      Path to = out.resolve(rel.substring(0, rel.length() - 4));
      try (FileOutput o = new FileOutput(to.resolveSibling(prefix + to.getFileName()))) {
        e.render(rel, p, o);
      }
    }
  }
}
