# redeye as the Java compiler of a Bazel build

These toolchains are those of `rules_java` with redeye in the place of JavaBuilder. BUILD files stay as they are.

```starlark
# MODULE.bazel
bazel_dep(name = "redeye_java", version = "0.1.0")
local_path_override(module_name = "redeye_java", path = "path/to/redeye/bazel/java")
```

```sh
export REDEYE_BIN=/path/to/redeye          # or have `redeye` on PATH
bazel build --extra_toolchains=@redeye_java//strict:all //...
```

There is one toolchain for each `--java_language_version`. Sources are compiled against the classes of the JDK in
`java_runtime` (remotejdk_25), as with `--java_runtime_version` of the build itself. `redeye_java_toolchains` in `defs.bzl` makes
toolchains with other options, JDKs or JavaBuilders.

## Error Prone: choose

The JavaBuilder of `rules_java` runs Error Prone. It fails builds for certain mistakes, such as assigning a variable to itself,
that the Java language allows. redeye has no such checks. So there are three sets of toolchains:

| `--extra_toolchains=` | Targets that Error Prone would check | What redeye cannot compile |
|---|---|---|
| `@redeye_java//strict:all` | go to JavaBuilder, checked as ever | JavaBuilder |
| `@redeye_java//fast:all` | are compiled by redeye, **without the checks** | JavaBuilder, with Error Prone |
| `@redeye_java//vanilla:all` | are compiled by redeye, **without the checks** | VanillaJavaBuilder, which has no Error Prone |

`strict` never lets a mistake pass that a build without redeye would report. With the default options that is every target: redeye
then only compiles those with `-XepDisableAllChecks` among their `javacopts`. **For the speed of redeye you have to give up Error
Prone in the build**, with `fast` or `vanilla`, or with `--javacopt=-XepDisableAllChecks`, and run the checks elsewhere, for example
in a build of its own on CI. With `fast`, whether a target is checked depends on whether redeye can compile it, so an Error Prone
error can appear when a target gets its first annotation processor.

## What redeye compiles, and what it leaves

A target goes to JavaBuilder with its arguments unchanged, and gives what it gives without redeye, if

- it has annotation processors, source jars, `-Werror`, or any option that is not known to make no difference;
- a source has an error: messages and `add_dep` hints are JavaBuilder's own;
- a source names a class of a jar that is no direct dependency (strict Java deps);
- its language version is one for which redeye has not been compared with javac (`compared()` allows 8 to 25), or JavaBuilder's JDK is
  not 24 or 25 (gated in `jb_native_with`; JavaBuilder CLI wiring is pending on this branch);
- redeye is not certain of the bytes that javac would write.

If only some files are refused for the last reason, a persistent worker has JavaBuilder compile just those, against the classes of the
others. Without a worker the whole target goes to JavaBuilder, since a JVM has to start in either case.

Class files, the order, dates and names of the entries of the jar, its manifest, the manifest proto and the empty side outputs are
those of JavaBuilder. These things differ:

- the compressed bytes inside the jar, since redeye packs with another deflate: the jars have the same contents but other digests, so
  a remote cache does not share them between a build with redeye and one without;
- warnings and notes that javac prints by default, such as `[removal]`, are not printed for what redeye compiles;
- the `.jdeps` file has the same explicit dependencies, but other jars can be missing or listed where JavaBuilder has it otherwise:
  those of annotations on the classes of dependencies are missing for example. Bazel uses these for its reduced class path, and
  falls back to the full one.

With `vanilla`, compare with JavaBuilder and not with VanillaJavaBuilder: that one writes no `Target-Label` and leaves the `.jdeps`
file and the manifest proto empty. Targets that redeye compiles have them; those that VanillaJavaBuilder compiles do not.

## Persistent workers

redeye understands `--persistent_worker`, several requests at a time (multiplex) and cancelling. JavaBuilder is started for the first
request that needs it, stays as long as the worker does and ends with it, also when the worker is killed.

`trace = True` in `redeye_java_toolchains` makes redeye say on standard error, which is the worker's log, what became of each target.
Path mapping (`--experimental_output_paths=strip`) is not supported: the path of the configuration is not mapped.
