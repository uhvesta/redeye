"""Bazel Starlark rules for compiling Java with redeye as a persistent worker."""

_DEFAULT_JAVA_RELEASE = "17"

RedeyeToolchainInfo = provider(
    doc = "Toolchain info exposing the redeye compiler and legacy JavaBuilder wrapper.",
    fields = {
        "compiler": "Executable redeye binary or wrapper.",
        "javabuilder": "Legacy JavaBuilder wrapper script (not wired into rules_java).",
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
        "release": attr.string(default = _DEFAULT_JAVA_RELEASE),
    },
    doc = """Defines a standalone redeye toolchain provider (`RedeyeToolchainInfo`).

This rule registers under the custom toolchain type `//bazel:redeye_java_toolchain_type`
rather than `@rules_java//toolchains:toolchain_type`. `redeye_java_library` currently
takes its `compiler` attribute directly and does not consume `ctx.toolchains`.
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

    # Note: Bazel strips @<paramfile> arguments into WorkRequest.arguments when
    # running with --strategy=RedeyeJavac=worker, leaving --persistent_worker as
    # the worker startup flag. Under --strategy=RedeyeJavac=local/sandboxed,
    # Bazel passes both --persistent_worker and @<paramfile> to the executable;
    # cli/main.blood currently enters run_worker_stdio() whenever
    # --persistent_worker is set, so non-worker fallback requires a separate
    # cli/main.blood guard to ignore --persistent_worker when sources are given.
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
        "release": attr.string(default = _DEFAULT_JAVA_RELEASE),
        "compiler": attr.label(
            executable = True,
            cfg = "exec",
            allow_single_file = True,
            mandatory = True,
        ),
    },
    doc = """Compiles Java sources using redeye as a Bazel persistent worker.

Requires `--strategy=RedeyeJavac=worker` until `cli/main.blood` handles
one-shot fallback when `--persistent_worker` is accompanied by `@<paramfile>`.
""",
)

def _rlocation_path(ctx, file):
    # Bazel's File provider has no .rlocation_path field in Starlark; derive it
    # from short_path (stripping "../" for external repos) and workspace_name.
    if file.short_path.startswith("../"):
        return file.short_path[3:]
    workspace = ctx.workspace_name if ctx.workspace_name else "_main"
    return workspace + "/" + file.short_path

def _sh_quote(value):
    return "'" + value.replace("'", "'\\''") + "'"

def _redeye_java_test_impl(ctx):
    runtime_jars = depset(
        transitive = [dep[RedeyeJavaInfo].runtime_jars for dep in ctx.attr.deps],
    )
    jar_files = runtime_jars.to_list()
    rloc_args = " ".join([_sh_quote(_rlocation_path(ctx, f)) for f in jar_files])

    runner = ctx.actions.declare_file(ctx.label.name + "_runner.sh")
    script = """#!/usr/bin/env bash
set -euo pipefail
RUNFILES_DIR="${{RUNFILES_DIR:-${{TEST_SRCDIR:-$0.runfiles}}}}"
_manifest_unescape() {{
    local s="$1"
    local out=""
    local i=0
    local len="${{#s}}"
    while [ "$i" -lt "$len" ]; do
        local ch="${{s:$i:1}}"
        if [ "$ch" = '\\' ] && [ $((i + 1)) -lt "$len" ]; then
            local nxt="${{s:$((i + 1)):1}}"
            case "$nxt" in
                s) out="${{out}} " ;;
                n) out="${{out}}"$'\\n' ;;
                b) out="${{out}}\\\\" ;;
                *) out="${{out}}\\\\${{nxt}}" ;;
            esac
            i=$((i + 2))
        else
            out="${{out}}${{ch}}"
            i=$((i + 1))
        fi
    done
    printf '%s' "$out"
}}
_rloc_lookup() {{
    local rloc="$1"
    if [ -e "${{RUNFILES_DIR}}/${{rloc}}" ]; then
        printf '%s' "${{RUNFILES_DIR}}/${{rloc}}"
        return 0
    fi
    if [ -n "${{RUNFILES_MANIFEST_FILE:-}}" ] && [ -f "${{RUNFILES_MANIFEST_FILE}}" ]; then
        local line k v rest
        while IFS= read -r line || [ -n "$line" ]; do
            line="${{line%$'\\r'}}"
            if [ "${{line# }}" != "$line" ]; then
                rest="${{line# }}"
                k="${{rest%% *}}"
                if [ "$k" = "$rest" ]; then
                    continue
                fi
                v="${{rest#* }}"
                k="$(_manifest_unescape "$k"; printf x)"
                k="${{k%x}}"
                if [ "$k" = "$rloc" ]; then
                    v="$(_manifest_unescape "$v"; printf x)"
                    v="${{v%x}}"
                    printf '%s' "$v"
                    return 0
                fi
            else
                k="${{line%% *}}"
                if [ "$k" = "$line" ]; then
                    continue
                fi
                v="${{line#* }}"
                if [ "$k" = "$rloc" ]; then
                    printf '%s' "$v"
                    return 0
                fi
            fi
        done < "${{RUNFILES_MANIFEST_FILE}}"
    fi
    printf '%s' "${{RUNFILES_DIR}}/${{rloc}}"
}}
CP=""
for rloc in {rloc_args}; do
    resolved="$(_rloc_lookup "$rloc")"
    if [ -n "$CP" ]; then
        CP="${{CP}}:${{resolved}}"
    else
        CP="${{resolved}}"
    fi
done
JAVA_BIN="java"
if [ -n "${{JAVA_HOME:-}}" ] && [ -x "${{JAVA_HOME}}/bin/java" ]; then
    JAVA_BIN="${{JAVA_HOME}}/bin/java"
fi
MAIN_CLASS={main_class}
EXPECTED={expected}
OUT="$("$JAVA_BIN" -cp "$CP" "$MAIN_CLASS")"
printf '%s\\n' "$OUT"
if [ -n "$EXPECTED" ] && [ "$OUT" != "$EXPECTED" ]; then
    printf "Expected '%s', got '%s'\\n" "$EXPECTED" "$OUT" >&2
    exit 1
fi
""".format(
        rloc_args = rloc_args,
        main_class = _sh_quote(ctx.attr.main_class),
        expected = _sh_quote(ctx.attr.expected_output),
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
