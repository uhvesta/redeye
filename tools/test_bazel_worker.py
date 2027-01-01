#!/usr/bin/env python3
"""End-to-end test for redeye's Bazel --persistent_worker protocol.

Sends single and multiplexed length-delimited `WorkRequest` protobufs over
stdin/stdout to `./build/redeye --persistent_worker`, verifying:
  1. Initial compile via @argfile producing `.jar`, `-hjar.jar`, and `.jdeps`
  2. JVM execution of emitted `.jar`
  3. Body-only incremental rebuild with updated input digest
  4. Multiplexed request batch (cancel request + compile request back-to-back)
  5. Optional real `bazel test` in `bazel/` if `bazel` is installed
"""

from __future__ import annotations

import argparse
import dataclasses
import glob
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import BinaryIO, Optional


# ---------------------------------------------------------------------------
# Minimal zero-dependency protobuf wire codec for Bazel Worker + Jdeps protos
# ---------------------------------------------------------------------------

WIRE_VARINT = 0
WIRE_I64 = 1
WIRE_LEN = 2
WIRE_I32 = 5


def encode_varint(value: int) -> bytes:
    if value < 0:
        value &= (1 << 64) - 1
    out = bytearray()
    while True:
        b = value & 0x7F
        value >>= 7
        if value == 0:
            out.append(b)
            break
        out.append(b | 0x80)
    return bytes(out)


def decode_varint(data: bytes, pos: int) -> tuple[int, int]:
    result = 0
    shift = 0
    while pos < len(data):
        b = data[pos]
        pos += 1
        result |= (b & 0x7F) << shift
        if (b & 0x80) == 0:
            return result, pos
        shift += 7
        if shift >= 64:
            raise ValueError("varint overflow")
    raise EOFError("truncated varint")


def read_varint_stream(stream: BinaryIO) -> Optional[int]:
    result = 0
    shift = 0
    while True:
        ch = stream.read(1)
        if not ch:
            if shift == 0:
                return None
            raise EOFError("truncated varint on stream")
        b = ch[0]
        result |= (b & 0x7F) << shift
        if (b & 0x80) == 0:
            return result
        shift += 7
        if shift >= 64:
            raise ValueError("varint overflow on stream")


def encode_tag(field_num: int, wire_type: int) -> bytes:
    return encode_varint((field_num << 3) | wire_type)


def encode_bytes_field(field_num: int, payload: bytes) -> bytes:
    return encode_tag(field_num, WIRE_LEN) + encode_varint(len(payload)) + payload


def encode_str_field(field_num: int, s: str) -> bytes:
    return encode_bytes_field(field_num, s.encode("utf-8"))


def encode_varint_field(field_num: int, v: int) -> bytes:
    return encode_tag(field_num, WIRE_VARINT) + encode_varint(v)


def write_delimited(msg: bytes) -> bytes:
    return encode_varint(len(msg)) + msg


def read_delimited_stream(stream: BinaryIO) -> Optional[bytes]:
    length = read_varint_stream(stream)
    if length is None:
        return None
    buf = bytearray()
    while len(buf) < length:
        chunk = stream.read(length - len(buf))
        if not chunk:
            raise EOFError(f"truncated delimited frame: expected {length}, got {len(buf)}")
        buf.extend(chunk)
    return bytes(buf)


def skip_field(data: bytes, pos: int, wire_type: int) -> int:
    if wire_type == WIRE_VARINT:
        _, nxt = decode_varint(data, pos)
        return nxt
    if wire_type == WIRE_I64:
        return pos + 8
    if wire_type == WIRE_LEN:
        length, nxt = decode_varint(data, pos)
        return nxt + length
    if wire_type == WIRE_I32:
        return pos + 4
    raise ValueError(f"unknown wire type {wire_type}")


@dataclasses.dataclass
class WorkerInput:
    path: str
    digest: bytes


@dataclasses.dataclass
class WorkRequest:
    arguments: list[str] = dataclasses.field(default_factory=list)
    inputs: list[WorkerInput] = dataclasses.field(default_factory=list)
    request_id: int = 0
    cancel: bool = False
    verbosity: int = 0
    sandbox_dir: str = ""


@dataclasses.dataclass
class WorkResponse:
    exit_code: int = 0
    output: str = ""
    request_id: int = 0
    was_cancelled: bool = False


@dataclasses.dataclass
class JdepsDep:
    path: str
    kind: int


@dataclasses.dataclass
class JdepsModel:
    rule_label: str = ""
    deps: list[JdepsDep] = dataclasses.field(default_factory=list)
    success: bool = False


def encode_work_request(req: WorkRequest) -> bytes:
    buf = bytearray()
    for arg in req.arguments:
        buf.extend(encode_str_field(1, arg))
    for inp in req.inputs:
        sub = bytearray()
        if inp.path:
            sub.extend(encode_str_field(1, inp.path))
        if inp.digest:
            sub.extend(encode_bytes_field(2, inp.digest))
        buf.extend(encode_bytes_field(2, bytes(sub)))
    if req.request_id != 0:
        buf.extend(encode_varint_field(3, req.request_id))
    if req.cancel:
        buf.extend(encode_varint_field(4, 1))
    if req.verbosity != 0:
        buf.extend(encode_varint_field(5, req.verbosity))
    if req.sandbox_dir:
        buf.extend(encode_str_field(6, req.sandbox_dir))
    return bytes(buf)


def decode_work_response(data: bytes) -> WorkResponse:
    resp = WorkResponse()
    pos = 0
    while pos < len(data):
        tag, pos = decode_varint(data, pos)
        field_num = tag >> 3
        wire_type = tag & 7
        if field_num == 1 and wire_type == WIRE_VARINT:
            val, pos = decode_varint(data, pos)
            resp.exit_code = val - (1 << 64) if val >= (1 << 63) else val
        elif field_num == 2 and wire_type == WIRE_LEN:
            length, pos = decode_varint(data, pos)
            resp.output = data[pos : pos + length].decode("utf-8", errors="replace")
            pos += length
        elif field_num == 3 and wire_type == WIRE_VARINT:
            val, pos = decode_varint(data, pos)
            resp.request_id = val - (1 << 64) if val >= (1 << 63) else val
        elif field_num == 4 and wire_type == WIRE_VARINT:
            val, pos = decode_varint(data, pos)
            resp.was_cancelled = val != 0
        else:
            pos = skip_field(data, pos, wire_type)
    return resp


def decode_jdeps(data: bytes) -> JdepsModel:
    model = JdepsModel()
    pos = 0
    while pos < len(data):
        tag, pos = decode_varint(data, pos)
        field_num = tag >> 3
        wire_type = tag & 7
        if field_num == 1 and wire_type == WIRE_LEN:
            length, pos = decode_varint(data, pos)
            sub = data[pos : pos + length]
            pos += length
            dep_path = ""
            dep_kind = 0
            spos = 0
            while spos < len(sub):
                stag, spos = decode_varint(sub, spos)
                sf = stag >> 3
                sw = stag & 7
                if sf == 1 and sw == WIRE_LEN:
                    slen, spos = decode_varint(sub, spos)
                    dep_path = sub[spos : spos + slen].decode("utf-8")
                    spos += slen
                elif sf == 2 and sw == WIRE_VARINT:
                    dep_kind, spos = decode_varint(sub, spos)
                else:
                    spos = skip_field(sub, spos, sw)
            model.deps.append(JdepsDep(path=dep_path, kind=dep_kind))
        elif field_num == 2 and wire_type == WIRE_LEN:
            length, pos = decode_varint(data, pos)
            model.rule_label = data[pos : pos + length].decode("utf-8")
            pos += length
        elif field_num == 3 and wire_type == WIRE_VARINT:
            val, pos = decode_varint(data, pos)
            model.success = val != 0
        else:
            pos = skip_field(data, pos, wire_type)
    return model


def sha256_bytes(path: Path) -> bytes:
    return hashlib.sha256(path.read_bytes()).digest()


# ---------------------------------------------------------------------------
# Self-test for the Python wire codec
# ---------------------------------------------------------------------------

def run_codec_self_test() -> None:
    req = WorkRequest(
        arguments=["--output", "out/app.jar", "App.java"],
        inputs=[WorkerInput(path="App.java", digest=b"\xde\xad\xbe\xef")],
        request_id=7,
        cancel=False,
    )
    framed = write_delimited(encode_work_request(req))
    assert len(framed) > 10
    # Verify response decoding
    raw_resp = (
        encode_varint_field(1, 0)
        + encode_str_field(2, "ok")
        + encode_varint_field(3, 7)
        + encode_varint_field(4, 1)
    )
    dec = decode_work_response(raw_resp)
    assert dec.exit_code == 0
    assert dec.output == "ok"
    assert dec.request_id == 7
    assert dec.was_cancelled is True
    print("[self-test] protobuf codec PASS")


# ---------------------------------------------------------------------------
# Live persistent worker e2e test
# ---------------------------------------------------------------------------

def detect_java_bin() -> Optional[str]:
    java_home = os.environ.get("JAVA_HOME")
    if java_home:
        cand = Path(java_home) / "bin" / "java"
        if cand.exists():
            return str(cand)
    home = Path.home()
    for pattern in (
        str(home / ".local-jdks" / "jdk24" / "*" / "Contents" / "Home" / "bin" / "java"),
        str(home / ".local-jdks" / "jdk24" / "*" / "bin" / "java"),
        str(home / ".local-jdks" / "jdk-24*" / "*" / "Contents" / "Home" / "bin" / "java"),
        str(home / ".local-jdks" / "jdk-24*" / "*" / "bin" / "java"),
        str(home / ".local-jdks" / "jdk-24*" / "Contents" / "Home" / "bin" / "java"),
        str(home / ".local-jdks" / "jdk-24*" / "bin" / "java"),
    ):
        matches = sorted(glob.glob(pattern))
        if matches:
            return matches[-1]
    return shutil.which("java")


def run_worker_e2e(redeye_bin: Path, java_bin: Optional[str]) -> None:
    with tempfile.TemporaryDirectory(prefix="redeye_worker_e2e_") as tmp:
        root = Path(tmp)
        src_dir = root / "src" / "demo"
        out_dir = root / "out"
        src_dir.mkdir(parents=True)
        out_dir.mkdir(parents=True)

        math_java = src_dir / "MathUtil.java"
        app_java = src_dir / "App.java"
        math_java.write_text(
            "package demo;\n"
            "public class MathUtil {\n"
            "    public static int add(int a, int b) { return a + b; }\n"
            "}\n",
            encoding="utf-8",
        )
        app_java.write_text(
            "package demo;\n"
            "public class App {\n"
            "    public static void main(String[] args) {\n"
            "        System.out.println(MathUtil.add(19, 23));\n"
            "    }\n"
            "}\n",
            encoding="utf-8",
        )

        jar_path = out_dir / "app.jar"
        hjar_path = out_dir / "app-hjar.jar"
        jdeps_path = out_dir / "app.jdeps"
        params_path = root / "compile.params"
        params_path.write_text(
            "\n".join(
                [
                    "--release",
                    "21",
                    "-cp",
                    "deps/core.jar:deps/util.jar",
                    "--output",
                    str(jar_path),
                    "--output_header",
                    str(hjar_path),
                    "--output_deps_proto",
                    str(jdeps_path),
                    "--target_label=//demo:app",
                    str(math_java),
                    str(app_java),
                ]
            )
            + "\n",
            encoding="utf-8",
        )

        proc = subprocess.Popen(
            [str(redeye_bin), "--persistent_worker"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert proc.stdin is not None and proc.stdout is not None and proc.stderr is not None

        try:
            # 1. Initial build via @argfile
            req1 = WorkRequest(
                arguments=[f"@{params_path}"],
                inputs=[
                    WorkerInput(path=str(math_java), digest=sha256_bytes(math_java)),
                    WorkerInput(path=str(app_java), digest=sha256_bytes(app_java)),
                    WorkerInput(path="deps/transitive.jar", digest=b"\x01\x02\x03\x04"),
                ],
                request_id=1,
            )
            proc.stdin.write(write_delimited(encode_work_request(req1)))
            proc.stdin.flush()

            raw1 = read_delimited_stream(proc.stdout)
            if raw1 is None:
                stderr_text = proc.stderr.read().decode("utf-8", errors="replace")
                raise RuntimeError(f"worker closed stdout on req1 (stderr={stderr_text!r})")
            resp1 = decode_work_response(raw1)
            assert resp1.exit_code == 0, f"req1 failed: {resp1}"
            assert resp1.request_id == 1, f"unexpected request_id: {resp1}"
            assert not resp1.was_cancelled

            # Verify .jar, -hjar.jar, and .jdeps
            assert jar_path.is_file(), "missing output .jar"
            assert hjar_path.is_file(), "missing output -hjar.jar"
            assert jdeps_path.is_file(), "missing output .jdeps"

            with zipfile.ZipFile(jar_path, "r") as zf:
                names = set(zf.namelist())
                assert "demo/MathUtil.class" in names, f"missing MathUtil.class in {names}"
                assert "demo/App.class" in names, f"missing App.class in {names}"

            with zipfile.ZipFile(hjar_path, "r") as zf:
                hnames = set(zf.namelist())
                assert "demo/MathUtil.class" in hnames
                assert "demo/App.class" in hnames

            jdeps = decode_jdeps(jdeps_path.read_bytes())
            assert jdeps.success, f"jdeps not successful: {jdeps}"
            assert jdeps.rule_label == "//demo:app", f"unexpected rule_label: {jdeps.rule_label}"
            dep_map = {d.path: d.kind for d in jdeps.deps}
            assert dep_map.get("deps/core.jar") == 0, f"expected EXPLICIT core.jar in {dep_map}"
            assert dep_map.get("deps/util.jar") == 0, f"expected EXPLICIT util.jar in {dep_map}"
            assert dep_map.get("deps/transitive.jar") == 1, f"expected IMPLICIT transitive.jar in {dep_map}"

            if java_bin:
                run1 = subprocess.run(
                    [java_bin, "-cp", str(jar_path), "demo.App"],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                assert run1.stdout.strip() == "42", f"expected 42, got {run1.stdout!r}"

            # 2. Body-only incremental rebuild (MathUtil returns a + b + 100)
            math_java.write_text(
                "package demo;\n"
                "public class MathUtil {\n"
                "    public static int add(int a, int b) { return a + b + 100; }\n"
                "}\n",
                encoding="utf-8",
            )
            req2 = WorkRequest(
                arguments=[f"@{params_path}"],
                inputs=[
                    WorkerInput(path=str(math_java), digest=sha256_bytes(math_java)),
                    WorkerInput(path=str(app_java), digest=sha256_bytes(app_java)),
                ],
                request_id=2,
            )
            proc.stdin.write(write_delimited(encode_work_request(req2)))
            proc.stdin.flush()

            raw2 = read_delimited_stream(proc.stdout)
            assert raw2 is not None, "worker closed stdout on req2"
            resp2 = decode_work_response(raw2)
            assert resp2.exit_code == 0, f"req2 failed: {resp2}"
            assert resp2.request_id == 2

            if java_bin:
                run2 = subprocess.run(
                    [java_bin, "-cp", str(jar_path), "demo.App"],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                assert run2.stdout.strip() == "142", f"expected 142, got {run2.stdout!r}"

            # 3. Multiplexed batch: send cancel (id=3) + compile (id=4) back-to-back
            req3_cancel = WorkRequest(request_id=3, cancel=True)
            req4_compile = WorkRequest(
                arguments=[f"@{params_path}"],
                inputs=[
                    WorkerInput(path=str(math_java), digest=sha256_bytes(math_java)),
                    WorkerInput(path=str(app_java), digest=sha256_bytes(app_java)),
                ],
                request_id=4,
            )
            proc.stdin.write(
                write_delimited(encode_work_request(req3_cancel))
                + write_delimited(encode_work_request(req4_compile))
            )
            proc.stdin.flush()

            raw3 = read_delimited_stream(proc.stdout)
            raw4 = read_delimited_stream(proc.stdout)
            assert raw3 is not None and raw4 is not None
            resp3 = decode_work_response(raw3)
            resp4 = decode_work_response(raw4)
            assert resp3.request_id == 3 and resp3.was_cancelled and resp3.exit_code == 0, f"bad cancel resp: {resp3}"
            assert resp4.request_id == 4 and not resp4.was_cancelled and resp4.exit_code == 0, f"bad mux resp: {resp4}"

            # 4. Warm helper JVM fallback in --persistent_worker (java.util.List + Streams + Turbine .ijar)
            stream_java = src_dir / "StreamWorkerDemo.java"
            stream_java.write_text(
                "package demo;\n"
                "import java.util.Arrays;\n"
                "import java.util.List;\n"
                "public class StreamWorkerDemo {\n"
                "    public static final int ANSWER = 42;\n"
                "    public static void main(String[] args) {\n"
                "        List<Integer> xs = Arrays.asList(20, 22);\n"
                "        int sum = xs.stream().mapToInt(Integer::intValue).sum();\n"
                "        System.out.println(sum);\n"
                "    }\n"
                "}\n",
                encoding="utf-8",
            )
            helper_jar = out_dir / "stream.jar"
            helper_hjar = out_dir / "stream-hjar.jar"
            helper_jdeps = out_dir / "stream.jdeps"
            req5_helper = WorkRequest(
                arguments=[
                    "--release",
                    "17",
                    "--output",
                    str(helper_jar),
                    "--output_header",
                    str(helper_hjar),
                    "--output_deps_proto",
                    str(helper_jdeps),
                    "--target_label=//demo:stream",
                    str(stream_java),
                ],
                inputs=[
                    WorkerInput(path=str(stream_java), digest=sha256_bytes(stream_java)),
                ],
                request_id=5,
            )
            proc.stdin.write(write_delimited(encode_work_request(req5_helper)))
            proc.stdin.flush()

            raw5 = read_delimited_stream(proc.stdout)
            assert raw5 is not None, "worker closed stdout on req5"
            resp5 = decode_work_response(raw5)
            assert resp5.exit_code == 0, f"req5 helper fallback failed: {resp5}"
            assert resp5.request_id == 5
            assert helper_jar.is_file() and helper_hjar.is_file() and helper_jdeps.is_file()
            assert helper_hjar.stat().st_size < helper_jar.stat().st_size, (
                f"expected Code-stripped ijar ({helper_hjar.stat().st_size}) < jar ({helper_jar.stat().st_size})"
            )
            if java_bin:
                run5 = subprocess.run(
                    [java_bin, "-cp", str(helper_jar), "demo.StreamWorkerDemo"],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                assert run5.stdout.strip() == "42", f"expected 42, got {run5.stdout!r}"

            # Close stdin -> graceful shutdown
            proc.stdin.close()
            rc = proc.wait(timeout=10)
            assert rc == 0, f"worker exited with {rc}"
            print("[worker-e2e] single, incremental, jar/ijar/jdeps, multiplex cancel, and helper JVM fallback PASS")
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def run_reuse_e2e(redeye_bin: Path) -> None:
    """What a worker keeps between requests: every answer is held against a cold compile of the same text."""
    exe = str(redeye_bin.resolve())
    env = dict(os.environ, REDEYE_JAVAC="off")
    with tempfile.TemporaryDirectory(prefix="redeye-reuse-") as tmp:
        root = Path(tmp).resolve()

        def write(base: Path, files: dict[str, str]) -> None:
            for name, text in files.items():
                (base / name).parent.mkdir(parents=True, exist_ok=True)
                (base / name).write_text(text, encoding="utf-8")

        def cold(base: Path, names: list[str], cp: str, out: str) -> dict[str, bytes]:
            args = ["--release", "21"] + (["-cp", cp] if cp else []) + ["--output", out] + names
            r = subprocess.run([exe, *args], cwd=str(base), env=env, capture_output=True, text=True)
            assert r.returncode == 0, r.stderr
            with zipfile.ZipFile(base / out) as z:
                return {n: z.read(n) for n in z.namelist() if n.endswith(".class")}

        write(root, {"lib/Lib.java": "package lib; public class Lib { public static int one() { return 1; } }\n"})
        cold(root, ["lib/Lib.java"], "", "lib.jar")
        a = "package p; class A { int f(int x) { return x + lib.Lib.one(); } }\n"
        files = {
            "p/A.java": a,
            "p/B.java": "package p; class B { Object g(A a) { return a.f(2); } }\n",
            "p/C.java": "package p; class C { int h() { return 3; } }\n",
        }
        proc = subprocess.Popen([exe, "--persistent_worker"], cwd=str(root), env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        assert proc.stdin is not None and proc.stdout is not None
        ids = [0]

        def ask(base: Path, digests: Optional[dict[str, bytes]], label: str = "") -> tuple[WorkResponse, str]:
            ids[0] += 1
            args = ["--verbose", "--release", "21", "-cp", "lib.jar", "--output", "out.jar", *files]
            inputs = [WorkerInput(path=n, digest=d) for n, d in (digests or {}).items()]
            sandbox = "" if base == root else str(base.relative_to(root))
            req = WorkRequest(arguments=args, inputs=inputs, request_id=ids[0], sandbox_dir=sandbox)
            proc.stdin.write(write_delimited(encode_work_request(req)))
            proc.stdin.flush()
            raw = read_delimited_stream(proc.stdout)
            assert raw is not None, f"the worker went away {label}"
            res = decode_work_response(raw)
            assert res.request_id == ids[0]
            m = re.search(r"compiled=\d+ read=\d+ jars=\d+", res.output)
            return res, m[0] if m else res.output

        def digests_of(base: Path) -> dict[str, bytes]:
            return {n: sha256_bytes(base / n) for n in [*files, "lib.jar"]}

        def same_as_cold(base: Path) -> None:
            with zipfile.ZipFile(base / "out.jar") as z:
                got = {n: z.read(n) for n in z.namelist() if n.endswith(".class")}
            assert got == cold(base, list(files), "lib.jar", "cold.jar"), "differs from a cold compile"

        try:
            write(root, files)
            first = digests_of(root)
            res, did = ask(root, first)
            assert res.exit_code == 0 and did == "compiled=3 read=3 jars=1", did
            same_as_cold(root)

            # With the same digests nothing is opened: the files are not even there.
            for n in [*files, "lib.jar"]:
                (root / n).rename(root / (n + ".away"))
            (root / "out.jar").unlink()
            res, did = ask(root, first)
            assert res.exit_code == 0 and did == "compiled=0 read=0 jars=0", did
            for n in [*files, "lib.jar"]:
                (root / (n + ".away")).rename(root / n)
            same_as_cold(root)

            # A body, then a signature that B looks at.
            for text, want in [
                (a.replace("return x", "return 5 * x"), "compiled=1 read=1 jars=0"),
                (a.replace("int f", "long f"), "compiled=2 read=1 jars=0"),
            ]:
                write(root, {"p/A.java": text})
                res, did = ask(root, digests_of(root))
                assert res.exit_code == 0 and did == want, did
                same_as_cold(root)

            # An error is told as often as it is asked for, and does not spoil what follows.
            for bad in ["package p; class A { int f(int x) { return y; } }\n", "package p; class A { int f(int x) { return x }\n"]:
                write(root, {"p/A.java": bad})
                assert ask(root, digests_of(root))[0].exit_code != 0
                assert ask(root, digests_of(root))[0].exit_code != 0
                write(root, {"p/A.java": a})
                assert ask(root, digests_of(root))[0].exit_code == 0
                same_as_cold(root)

            # Another jar at the same path.
            write(root, {"lib/Lib.java": "package lib; public class Lib { public static long one() { return 1; } }\n"})
            cold(root, ["lib/Lib.java"], "", "lib.jar")
            assert ask(root, digests_of(root))[0].exit_code != 0, "the new jar was not looked at"
            write(root, {"lib/Lib.java": "package lib; public class Lib { public static short one() { return 1; } }\n"})
            cold(root, ["lib/Lib.java"], "", "lib.jar")
            assert ask(root, digests_of(root))[0].exit_code == 0
            same_as_cold(root)

            # Without digests size and time tell.
            assert ask(root, None)[0].exit_code == 0
            write(root, {"p/C.java": files["p/C.java"].replace("3", "44")})
            assert ask(root, None)[0].exit_code == 0
            same_as_cold(root)

            # Each request in a directory of its own, as sandboxed and multiplexed workers get them.
            for k in range(3):
                box = root / f"box/{k}"
                write(box, {**files, "p/C.java": files["p/C.java"].replace("3", str(k // 2))})
                (box / "lib.jar").write_bytes((root / "lib.jar").read_bytes())
                res, did = ask(box, digests_of(box))
                assert res.exit_code == 0, res
                if k == 1:
                    assert did == "compiled=0 read=0 jars=0", did
                same_as_cold(box)

            proc.stdin.close()
            assert proc.wait(timeout=10) == 0
            print("[worker-reuse] unchanged, body, signature, errors, another jar, no digests, sandboxes PASS")
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def build_bazel_test_cmd(bazel_bin: str, env: dict[str, str]) -> list[str]:
    cmd = [
        bazel_bin,
        "test",
        "//...",
        "--strategy=RedeyeJavac=worker",
        "--action_env=REDEYE_BIN",
        "--action_env=HOME",
    ]
    if env.get("JAVA_HOME"):
        cmd.append("--test_env=JAVA_HOME")
    if env.get("HOME"):
        cmd.append("--test_env=HOME")
    cmd.append("--test_output=errors")
    return cmd


def run_bazel_cmd_self_test() -> None:
    cmd_both = build_bazel_test_cmd("bazel", {"JAVA_HOME": "/jdk", "HOME": "/home/u"})
    assert "--test_env=JAVA_HOME" in cmd_both
    assert "--test_env=HOME" in cmd_both
    assert "--action_env=REDEYE_BIN" in cmd_both
    assert "--action_env=HOME" in cmd_both
    assert "--strategy=RedeyeJavac=worker" in cmd_both
    assert cmd_both[:3] == ["bazel", "test", "//..."]

    cmd_home_only = build_bazel_test_cmd("bazel", {"HOME": "/home/u"})
    assert "--test_env=JAVA_HOME" not in cmd_home_only
    assert "--test_env=HOME" in cmd_home_only

    cmd_neither = build_bazel_test_cmd("bazel", {})
    assert "--test_env=JAVA_HOME" not in cmd_neither
    assert "--test_env=HOME" not in cmd_neither
    print("[self-test] bazel test env propagation PASS")


def run_bazel_e2e(repo_root: Path, redeye_bin: Path) -> None:
    bazel_bin = shutil.which("bazel")
    if not bazel_bin:
        print("[bazel-e2e] SKIPPED (bazel not installed)")
        return
    bazel_dir = repo_root / "bazel"
    if not (bazel_dir / "MODULE.bazel").is_file():
        print("[bazel-e2e] SKIPPED (bazel/MODULE.bazel missing)")
        return

    env = os.environ.copy()
    env["REDEYE_BIN"] = str(redeye_bin.resolve())
    cmd = build_bazel_test_cmd(bazel_bin, env)
    print(f"[bazel-e2e] running: {' '.join(cmd)} in {bazel_dir}")
    res = subprocess.run(cmd, cwd=str(bazel_dir), env=env, capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stdout)
        print(res.stderr, file=sys.stderr)
        raise RuntimeError(f"bazel test failed with rc={res.returncode}")
    print("[bazel-e2e] bazel test //... PASS")


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="E2E test for redeye Bazel persistent worker.")
    parser.add_argument("--redeye", default="./build/redeye", help="Path to redeye binary")
    parser.add_argument("--self-test", action="store_true", help="Run Python protobuf codec self-test only")
    parser.add_argument("--skip-bazel", action="store_true", help="Skip running `bazel test //...`")
    args = parser.parse_args(argv)

    run_codec_self_test()
    run_bazel_cmd_self_test()
    if args.self_test:
        return 0

    redeye_bin = Path(args.redeye)
    if not redeye_bin.is_file():
        print(f"[error] redeye binary not found at {redeye_bin}", file=sys.stderr)
        return 2

    java_bin = detect_java_bin()
    run_worker_e2e(redeye_bin, java_bin)
    run_reuse_e2e(redeye_bin)

    if not args.skip_bazel:
        repo_root = Path(__file__).resolve().parent.parent
        run_bazel_e2e(repo_root, redeye_bin)

    return 0


if __name__ == "__main__":
    sys.exit(main())
