package junitbuild.generator.model;

/** Java twin of junit-framework's Kotlin data class, which its jte templates use. */
public final class JRE {
  private final int version;
  private final String since;

  public JRE(int version, String since) {
    this.version = version;
    this.since = since;
  }

  public int getVersion() {
    return version;
  }

  public String getSince() {
    return since;
  }
}
