"""Bazel Starlark rules for compiling Java with redeye as a persistent worker."""

RedeyeToolchainInfo = provider(
    doc = "Toolchain info exposing the redeye compiler and JavaBuilder drop-in wrapper.",
    fields = {
        "compiler": "Executable redeye binary or wrapper.",
        "javabuilder": "Drop-in JavaBuilder wrapper script forwarding to redeye.",
        "release": "Default Java --release version.",
    },
)

def _redeye_java_toolchain_impl(ctx):
    return [
        platform_common.ToolchainInfo(
            redeye = RedeyeToolchainInfo(
                compiler = ctx.executable.compiler,
                javabuilder = ctx.executable.javabuilder,
                release = ctx.attr.release,
            ),
        ),
    ]

redeye_java_toolchain = rule(
    implementation = _redeye_java_toolchain_impl,
    attrs = {
        "compiler": attr.label(
            executable = True,
            cfg = "exec",
            allow_single_file = True,
            mandatory = True,
        ),
        "javabuilder": attr.label(
            executable = True,
            cfg = "exec",
            allow_single_file = True,
            mandatory = True,
        ),
        "release": attr.string(default = "17"),
    },
    doc = """Defines a redeye Java toolchain for Bazel.

To use redeye as a drop-in JavaBuilder with rules_java `java_library` / `java_test`:
    java_toolchain(
        name = "redeye_rules_java_toolchain",
        javabuilder = ["//bazel:redeye_javabuilder"],
        source_version = "17",
        target_version = "17",
    )
    bazel build //... --extra_toolchains=//bazel:redeye_java_toolchain
""",
)

RedeyeJavaInfo = provider(
    doc = "Compilation and runtime outputs produced by redeye_java_library.",
    fields = {
        "class_jar": "Output .jar containing compiled .class files.",
        "header_jar": "Output -hjar.jar containing header-only .class files.",
        "jdeps": "Output .jdeps protobuf file.",
        "compile_jars": "Depset of header/class jars for downstream compilation.",
        "runtime_jars": "Depset of transitive runtime class jars.",
    },
)

def _redeye_java_library_impl(ctx):
    class_jar = ctx.actions.declare_file(ctx.label.name + ".jar")
    header_jar = ctx.actions.declare_file(ctx.label.name + "-hjar.jar")
    jdeps_file = ctx.actions.declare_file(ctx.label.name + ".jdeps")

    dep_compile_jars = depset(
        transitive = [dep[RedeyeJavaInfo].compile_jars for dep in ctx.attr.deps],
    )
    dep_runtime_jars = depset(
        transitive = [dep[RedeyeJavaInfo].runtime_jars for dep in ctx.attr.deps],
    )

    cp_list = [f.path for f in dep_compile_jars.to_list()]

    worker_args = ctx.actions.args()
    worker_args.use_param_file("@%s", use_always = True)
    worker_args.set_param_file_format("multiline")
    worker_args.add("--release", ctx.attr.release)
    if cp_list:
        worker_args.add("-cp", ":".join(cp_list))
    worker_args.add("--output", class_jar.path)
    worker_args.add("--output_header", header_jar.path)
    worker_args.add("--output_deps_proto", jdeps_file.path)
    worker_args.add("--target_label=" + str(ctx.label))
    worker_args.add_all(ctx.files.srcs)

    ctx.actions.run(
        mnemonic = "RedeyeJavac",
        progress_message = "Compiling Java (redeye worker) %s" % ctx.label,
        executable = ctx.executable.compiler,
        arguments = ["--persistent_worker", worker_args],
        inputs = depset(ctx.files.srcs, transitive = [dep_compile_jars]),
        outputs = [class_jar, header_jar, jdeps_file],
        use_default_shell_env = True,
        execution_requirements = {
            "supports-workers": "1",
            "supports-multiplex-workers": "1",
            "requires-worker-protocol": "proto",
        },
    )

    return [
        DefaultInfo(files = depset([class_jar, header_jar, jdeps_file])),
        RedeyeJavaInfo(
            class_jar = class_jar,
            header_jar = header_jar,
            jdeps = jdeps_file,
            compile_jars = depset([header_jar], transitive = [dep_compile_jars]),
            runtime_jars = depset([class_jar], transitive = [dep_runtime_jars]),
        ),
    ]

redeye_java_library = rule(
    implementation = _redeye_java_library_impl,
    attrs = {
        "srcs": attr.label_list(
            allow_files = [".java"],
            mandatory = True,
        ),
        "deps": attr.label_list(
            providers = [RedeyeJavaInfo],
        ),
        "release": attr.string(default = "21"),
        "compiler": attr.label(
            executable = True,
            cfg = "exec",
            allow_single_file = True,
            mandatory = True,
        ),
    },
    doc = "Compiles Java sources using redeye as a Bazel persistent worker.",
)

def _redeye_java_test_impl(ctx):
    runtime_jars = depset(
        transitive = [dep[RedeyeJavaInfo].runtime_jars for dep in ctx.attr.deps],
    )
    jar_files = runtime_jars.to_list()
    cp_entries = ["$RUNFILES_DIR/_main/" + f.short_path for f in jar_files]

    runner = ctx.actions.declare_file(ctx.label.name + "_runner.sh")
    script = """#!/usr/bin/env bash
set -euo pipefail
RUNFILES_DIR="${{TEST_SRCDIR:-$0.runfiles}}"
JAVA_BIN="java"
if [ -n "${{JAVA_HOME:-}}" ] && [ -x "${{JAVA_HOME}}/bin/java" ]; then
    JAVA_BIN="${{JAVA_HOME}}/bin/java"
fi
OUT="$("$JAVA_BIN" -cp "{cp}" "{main_class}")"
echo "$OUT"
if [ -n "{expected}" ] && [ "$OUT" != "{expected}" ]; then
    echo "Expected '{expected}', got '$OUT'" >&2
    exit 1
fi
""".format(
        cp = ":".join(cp_entries),
        main_class = ctx.attr.main_class,
        expected = ctx.attr.expected_output,
    )
    ctx.actions.write(output = runner, content = script, is_executable = True)

    return [
        DefaultInfo(
            executable = runner,
            runfiles = ctx.runfiles(files = jar_files),
        ),
    ]

redeye_java_test = rule(
    implementation = _redeye_java_test_impl,
    test = True,
    attrs = {
        "deps": attr.label_list(
            providers = [RedeyeJavaInfo],
            mandatory = True,
        ),
        "main_class": attr.string(mandatory = True),
        "expected_output": attr.string(default = ""),
    },
    doc = "Executes a redeye-compiled Java main class on the JVM as a Bazel test.",
)
