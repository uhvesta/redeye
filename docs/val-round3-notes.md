# Validation Round 3 Build Notes

Concise record of verified build configuration quirks for the Round 3 cohort in `tools/corpus/val_round3.tsv`. No host paths or unmeasured counts are recorded here.

## Compiler Release / Host JDK Quirks

- **`quarkus` (`388550513673`):** `independent-projects/parent/pom.xml` sets `<maven.compiler.release>21</maven.compiler.release>` (with `source`, `target`, `testSource`, `testTarget`, and `testRelease` derived from it). Updated `tools/corpus/val_round3.tsv` from `17` to `21`.
- **`flink` (`5d9cdeb90133`):** `pom.xml` defaults to `<source.java.version>11</source.java.version>`, `<target.java.version>17</target.java.version>`, and `<maven.compiler.release>${source.java.version}</maven.compiler.release>` (`release=11` / `target=17`), with select profiles overriding `<target.java.version>11</target.java.version>`.
- **`kafka` (`5ee4149f8257`):** `build.gradle` sets `minNonClientJavaVersion = 17` and `minClientJavaVersion = 11`, applying `options.release = 11` to 7 modules listed in `modulesNeedingJava11`: `:clients`, `:generator`, `:streams`, `:streams:test-utils`, `:streams:examples`, `:streams:streams-scala`, and `:test-common:test-common-util`.
- **`hibernate-orm` (`b9be6fd32c28`):** `gradle.properties` sets `orm.jdk.min=25` (and `orm.jdk.max=27`) with baseline `orm.jdk.base=17`; `settings.gradle` wires `jdkVersions.baseline` as the `baseline` version.
- **`spring-framework` (`afe05864294a`):** `buildSrc/src/main/java/org/springframework/build/JavaConventions.java` sets `DEFAULT_RELEASE_VERSION = JavaLanguageVersion.of(17)` and passes it via `options.getRelease()` (so `-release 17` by default, with higher versions only on `Java<N>` multi-release tasks); `MultiReleaseJarPlugin.java` uses host JDK `25` (`JavaVersion.VERSION_25` / `JavaLanguageVersion.of(25)`) for `jar --validate` when available.

## Submodules

- **`cassandra` (`afbf83d68d22`):** `.gitmodules` declares submodule `modules/accord` (`apache/cassandra-accord`), which is uninitialized (empty directory) in the shallow/non-recursive checkout.

## Annotation Processors, Error Prone, and Lombok

- Round 3 builds include legitimate annotation processors, Error Prone, and Lombok plugins that must be accounted for when configuring or comparing compiler runs (for example, `errorprone` in `trino`, `hibernate-orm`, `micronaut-core`, and `jooq`; `lombok` in `micronaut-core`; and `jmhGeneratorAnnProcess` in `kafka`, alongside other project APs).

## JVM Heap (`-Xmx`) Requirements

- **`trino` (`7f3746a7fa0b`):** `.mvn/jvm.config` specifies `-Xmx8192m` (`8g`).
- **`quarkus` (`388550513673`):** `.mvn/jvm.config` specifies `-Xmx5g` (`5g`).
