"""`redeye_java_toolchains`: the default toolchains of rules_java with redeye in place of JavaBuilder."""

load("@rules_java//java/common:java_common.bzl", "java_common")
load("@rules_java//toolchains:default_java_toolchain.bzl", "BASE_JDK9_JVM_OPTS", "DEFAULT_TOOLCHAIN_CONFIGURATION", "default_java_toolchain")

# Language versions for which toolchains are defined, as in rules_java.
VERSIONS = ["8", "9", "10", "11", "17", "21", "25"]

def _binary_impl(ctx):
    out = ctx.actions.declare_file(ctx.label.name)
    ctx.actions.symlink(output = out, target_file = ctx.file.src, is_executable = True)
    return [DefaultInfo(executable = out, files = depset([out]))]

redeye_binary = rule(
    implementation = _binary_impl,
    attrs = {"src": attr.label(allow_single_file = True, mandatory = True)},
    executable = True,
)

def _config_impl(ctx):
    runtime = ctx.attr.java_runtime[java_common.JavaRuntimeInfo]
    lines = ["java=" + runtime.java_executable_exec_path, "jar=" + ctx.file.javabuilder.path, "error_prone=" + ctx.attr.error_prone]
    lines += ["jvm_opt=" + o for o in ctx.attr.jvm_opts]
    if ctx.attr.trace:
        lines.append("trace=1")
    out = ctx.actions.declare_file(ctx.label.name + ".txt")
    ctx.actions.write(out, "\n".join(lines) + "\n")
    return [
        DefaultInfo(files = depset([out])),
        OutputGroupInfo(tools = depset([ctx.file.javabuilder], transitive = [runtime.files])),
    ]

_config = rule(
    implementation = _config_impl,
    attrs = {
        "java_runtime": attr.label(providers = [java_common.JavaRuntimeInfo], mandatory = True),
        "javabuilder": attr.label(allow_single_file = [".jar"], mandatory = True),
        "jvm_opts": attr.string_list(),
        "error_prone": attr.string(values = ["strict", "skip", "absent"], mandatory = True),
        "trace": attr.bool(),
    },
    doc = "Tells redeye where the real JavaBuilder and its JDK are.",
)

def redeye_java_toolchains(
        name,
        error_prone = "strict",
        java_runtime = Label("@rules_java//toolchains:remotejdk_25"),
        javabuilder = None,
        redeye = Label(":redeye"),
        trace = False,
        versions = VERSIONS,
        **kwargs):
    """Defines a toolchain for each language version. Register them with `--extra_toolchains=//that/package:all`.

    Args:
      name: prefix of the targets.
      error_prone: "strict": what Error Prone would check is left to JavaBuilder. "skip": redeye compiles without those
        checks. "absent": as "skip", and what is left to JavaBuilder goes to the one without Error Prone.
      java_runtime: the JDK that runs JavaBuilder and whose classes sources are compiled against.
      javabuilder: the deploy jar of JavaBuilder; by default that of rules_java for `error_prone`.
      redeye: the redeye binary, an executable target.
      trace: whether redeye says on standard error what became of each target.
      versions: the values of --java_language_version.
      **kwargs: as in `default_java_toolchain`.
    """
    if not javabuilder:
        javabuilder = Label("@remote_java_tools//:VanillaJavaBuilder") if error_prone == "absent" else Label("@remote_java_tools//:JavaBuilder")
    _config(
        name = name + "_config",
        java_runtime = java_runtime,
        javabuilder = javabuilder,
        jvm_opts = BASE_JDK9_JVM_OPTS,
        error_prone = error_prone,
        trace = trace,
    )
    native.filegroup(
        name = name + "_config_tools",
        srcs = [name + "_config"],
        output_group = "tools",
    )
    for version in versions:
        default_java_toolchain(
            name = "%s_%s" % (name, version),
            configuration = DEFAULT_TOOLCHAIN_CONFIGURATION,
            source_version = version,
            target_version = version,
            java_runtime = java_runtime,
            javabuilder = [redeye],
            javabuilder_data = [name + "_config", name + "_config_tools"],
            javabuilder_jvm_opts = ["--javabuilder", "--config=$(execpath %s_config)" % name],
            **kwargs
        )
