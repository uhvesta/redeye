"""Brings a redeye binary into the build."""

def _redeye_binary_impl(rctx):
    path = rctx.getenv("REDEYE_BIN") or rctx.which("redeye")
    if not path:
        # Nothing is wrong until one of the toolchains is used.
        rctx.file("redeye", "#!/bin/sh\necho 'set REDEYE_BIN to the redeye binary, or put it on PATH' >&2\nexit 1\n")
    else:
        # A copy: Bazel then sees a new binary as a new input of all Java compiles.
        source = rctx.path(str(path))
        rctx.watch(source)
        result = rctx.execute(["cp", str(source.realpath), "redeye"])
        if result.return_code:
            fail(result.stderr)
    rctx.file("BUILD.bazel", "exports_files([\"redeye\"])\n")

_redeye_binary = repository_rule(
    implementation = _redeye_binary_impl,
    environ = ["REDEYE_BIN"],
    local = True,
)

def _redeye_impl(_mctx):
    _redeye_binary(name = "redeye_binary")

redeye = module_extension(implementation = _redeye_impl)
