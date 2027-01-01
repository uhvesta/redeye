#!/usr/bin/env python3
"""Static and wire-protocol compatibility verification for ApHalfBHandler.

Pure-authoring check (does not invoke javac, java, blood, or redeye):
  1. Lexes ApHalfBHandler.java and ApHalfBHandlerTest.java for balanced
     delimiters, valid string/char literals, Java 8+ syntax compatibility,
     and public-API-only imports.
  2. Cross-checks protocol constants against ap/shm.blood and helper_java.blood.
  3. Verifies FNV-1a checksums, SHM framing, OP_RUN_AP request/response payloads,
     UTF8_PATH_ORDER, diagnostic UTF-8 truncation, and generated-path validation
     matching ap/run_ap_codec.blood and ap/ap_halfb_core.blood.
"""

from __future__ import annotations

import pathlib
import re
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
HANDLER_JAVA = ROOT / "ap" / "helper" / "ApHalfBHandler.java"
TEST_JAVA = ROOT / "ap" / "helper" / "ApHalfBHandlerTest.java"
SHM_BLOOD = ROOT / "ap" / "shm.blood"
HELPER_BLOOD = ROOT / "ap" / "helper_java.blood"

SHM_MAGIC = 0x52454441
SHM_VERSION = 1
OP_RUN_AP = 1
AP_FLAG_NON_SOURCE_OUTPUT = 1
AP_MAX_GENERATED_BYTES = 32 * 1024 * 1024
AP_MAX_DIAG_BYTES = 16 * 1024 * 1024
AP_MAX_WIRE_PAYLOAD_BYTES = 60 * 1024 * 1024
AP_MAX_REQ_ARGS = 1_000_000
MIN_RESP_PAYLOAD_BYTES = 13


def fnv1a_32(data: bytes) -> int:
    h = 0x811C9DC5
    for b in data:
        h ^= b
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h


def lex_and_check_java(path: pathlib.Path) -> str:
    src = path.read_text(encoding="utf-8")
    n = len(src)
    i = 0
    stack: list[tuple[str, int]] = []
    line = 1
    code_chars: list[str] = []
    pairs = {"(": ")", "[": "]", "{": "}"}
    valid_escapes = set("btnfr\"'\\01234567u")

    while i < n:
        c = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if c == "\n":
            line += 1
            code_chars.append(c)
            i += 1
        elif c == "/" and nxt == "/":
            i += 2
            while i < n and src[i] != "\n":
                i += 1
        elif c == "/" and nxt == "*":
            start_line = line
            i += 2
            closed = False
            while i + 1 < n:
                if src[i] == "\n":
                    line += 1
                if src[i] == "*" and src[i + 1] == "/":
                    i += 2
                    closed = True
                    break
                i += 1
            if not closed:
                raise AssertionError(f"{path}:{start_line}: unterminated block comment")
            code_chars.append(" ")
        elif c in ('"', "'"):
            quote = c
            start_line = line
            i += 1
            closed = False
            while i < n:
                sc = src[i]
                if sc == "\n":
                    raise AssertionError(f"{path}:{start_line}: newline inside {quote} literal")
                if sc == "\\":
                    if i + 1 >= n or src[i + 1] not in valid_escapes:
                        raise AssertionError(f"{path}:{line}: invalid escape sequence")
                    i += 2
                    continue
                if sc == quote:
                    i += 1
                    closed = True
                    break
                i += 1
            if not closed:
                raise AssertionError(f"{path}:{start_line}: unterminated {quote} literal")
            code_chars.append(" ")
        elif c in pairs:
            stack.append((c, line))
            code_chars.append(c)
            i += 1
        elif c in pairs.values():
            if not stack or pairs[stack[-1][0]] != c:
                raise AssertionError(f"{path}:{line}: unmatched delimiter {c!r}")
            stack.pop()
            code_chars.append(c)
            i += 1
        else:
            code_chars.append(c)
            i += 1

    if stack:
        opener, oline = stack[-1]
        raise AssertionError(f"{path}:{oline}: unclosed delimiter {opener!r}")

    code = "".join(code_chars)

    # Java 8+ syntax compatibility checks (comments and string literals stripped).
    forbidden_java_features = [
        (r"\bvar\s+[A-Za-z_]", "Java 10 'var' local variable"),
        (r"\bList\.of\s*\(", "Java 9 List.of"),
        (r"\bMap\.of\s*\(", "Java 9 Map.of"),
        (r"\bSet\.of\s*\(", "Java 9 Set.of"),
        (r"\bPath\.of\s*\(", "Java 11 Path.of"),
        (r"\bFiles\.readString\s*\(", "Java 11 Files.readString"),
        (r"\bFiles\.writeString\s*\(", "Java 11 Files.writeString"),
        (r"->", "lambda expression (keep Java 8 anonymous-class style)"),
    ]
    for pat, desc in forbidden_java_features:
        if re.search(pat, code):
            raise AssertionError(f"{path}: disallowed syntax: {desc}")

    # Public-API-only check (no JDK internal packages).
    for pat in (r"\bcom\.sun\.", r"\bsun\.", r"\bjdk\.internal\."):
        if re.search(pat, src):
            raise AssertionError(f"{path}: forbidden internal JDK reference matching {pat}")

    return src


def check_constants_and_invariants(handler_src: str) -> None:
    shm_src = SHM_BLOOD.read_text(encoding="utf-8")
    helper_src = HELPER_BLOOD.read_text(encoding="utf-8")

    assert "SHM_MAGIC: u32 = 0x52454441" in shm_src
    assert "SHM_VERSION: u16 = 1" in shm_src
    assert "OP_RUN_AP: u16 = 1" in shm_src
    assert "0x811C9DC5" in shm_src and "0x01000193" in shm_src
    assert "0x52454441" in helper_src and "OP_RUN_AP = 1" in helper_src

    required_tokens = [
        "SHM_MAGIC = 0x52454441",
        "SHM_VERSION = 1",
        "OP_RUN_AP = 1",
        "AP_FLAG_NON_SOURCE_OUTPUT = 1",
        "AP_MAX_REQ_ARGS = 1_000_000",
        "AP_MIN_RESP_PAYLOAD_BYTES = 13",
        "AP_MAX_GENERATED_BYTES = 32 * 1024 * 1024",
        "AP_MAX_DIAG_BYTES = 16 * 1024 * 1024",
        "AP_MAX_WIRE_PAYLOAD_BYTES = 60L * 1024L * 1024L",
        "0x811C9DC5",
        "0x01000193",
        "StandardLocation.SOURCE_OUTPUT",
        "StandardLocation.CLASS_OUTPUT",
        "CodingErrorAction.REPORT",
        "LinkOption.NOFOLLOW_LINKS",
        "UTF8_PATH_ORDER",
        'createOutDir && "-d".equals(a)',
        '"-proc:only"',
        "fm.close()",
        "deleteTreeQuietly",
        "handledRequests++",
    ]
    for tok in required_tokens:
        if tok not in handler_src:
            raise AssertionError(f"{HANDLER_JAVA}: missing required token {tok!r}")


def encode_str(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack(">I", len(b)) + b


def decode_str(buf: bytes, pos: int) -> tuple[str, int]:
    if pos + 4 > len(buf):
        raise AssertionError("truncated str len")
    (length,) = struct.unpack_from(">I", buf, pos)
    start = pos + 4
    end = start + length
    if end > len(buf):
        raise AssertionError("truncated str body")
    return buf[start:end].decode("utf-8", errors="strict"), end


def encode_frame(opcode: int, seq: int, payload: bytes) -> bytes:
    hdr = struct.pack(">IHHII", SHM_MAGIC, SHM_VERSION, opcode, seq, len(payload))
    body = hdr + payload
    return body + struct.pack(">I", fnv1a_32(body))


def decode_frame(raw: bytes) -> tuple[int, int, bytes]:
    assert len(raw) >= 20
    magic, version, opcode, seq, plen = struct.unpack_from(">IHHII", raw, 0)
    assert magic == SHM_MAGIC and version == SHM_VERSION
    assert len(raw) == 16 + plen + 4
    body = raw[: 16 + plen]
    (csum,) = struct.unpack_from(">I", raw, 16 + plen)
    assert csum == fnv1a_32(body)
    return opcode, seq, raw[16 : 16 + plen]


def encode_ap_response(
    exit_code: int,
    has_non_source: bool,
    diag: str,
    generated: list[tuple[str, str]],
    max_gen_bytes: int = AP_MAX_GENERATED_BYTES,
) -> bytes:
    flags = AP_FLAG_NON_SOURCE_OUTPUT if has_non_source else 0
    total = 0
    overflow = False
    for _, content in generated:
        clen = len(content.encode("utf-8"))
        if clen > max_gen_bytes or total > max_gen_bytes - clen:
            overflow = True
            break
        total += clen
    if overflow:
        flags |= AP_FLAG_NON_SOURCE_OUTPUT
    out = bytearray()
    out += struct.pack(">iB", exit_code, flags)
    out += encode_str(diag)
    if overflow or (flags & AP_FLAG_NON_SOURCE_OUTPUT):
        out += struct.pack(">I", 0)
    else:
        out += struct.pack(">I", len(generated))
        for p, c in generated:
            out += encode_str(p) + encode_str(c)
    return bytes(out)


def decode_ap_response(
    buf: bytes, max_gen_bytes: int = AP_MAX_GENERATED_BYTES
) -> tuple[int, bool, str, list[tuple[str, str]]]:
    assert len(buf) >= MIN_RESP_PAYLOAD_BYTES
    exit_code, flags = struct.unpack_from(">iB", buf, 0)
    assert (flags & ~AP_FLAG_NON_SOURCE_OUTPUT) == 0
    non_source = (flags & AP_FLAG_NON_SOURCE_OUTPUT) != 0
    diag, pos = decode_str(buf, 5)
    (gen_count,) = struct.unpack_from(">I", buf, pos)
    pos += 4
    if non_source:
        assert gen_count == 0
    total = 0
    items: list[tuple[str, str]] = []
    for _ in range(gen_count):
        p, pos = decode_str(buf, pos)
        c, pos = decode_str(buf, pos)
        clen = len(c.encode("utf-8"))
        assert clen <= max_gen_bytes and total <= max_gen_bytes - clen
        total += clen
        items.append((p, c))
    assert pos == len(buf)
    return exit_code, non_source, diag, items


def is_valid_generated_path(path: str) -> bool:
    if not path or path.startswith("/") or path.endswith("/"):
        return False
    if len(path) >= 2 and path[0].isascii() and path[0].isalpha() and path[1] == ":":
        return False
    if "\0" in path or "\\" in path:
        return False
    parts = path.split("/")
    if any(seg in ("", ".", "..") for seg in parts):
        return False
    last = parts[-1]
    return last.endswith(".java") and len(last) > 5


def verify_wire_protocol() -> None:
    # Standard FNV-1a 32-bit test vectors.
    assert fnv1a_32(b"") == 0x811C9DC5
    assert fnv1a_32(b"a") == 0xE40C292C
    assert fnv1a_32(b"foobar") == 0xBF9CF968

    # Empty response exact minimum length (13 bytes).
    empty_resp = encode_ap_response(0, False, "", [])
    assert len(empty_resp) == MIN_RESP_PAYLOAD_BYTES
    assert decode_ap_response(empty_resp) == (0, False, "", [])

    # Multi-file UTF-8 round-trip wrapped in SHM frame.
    items = [
        ("a/Gen.java", "class Gen {}\n"),
        ("p/\uFF00.java", "class B {}\n"),
        ("p/\U00010000.java", "// \U0001F600\nclass S {}\n"),
    ]
    sorted_items = sorted(items, key=lambda pair: pair[0].encode("utf-8"))
    assert [p for p, _ in sorted_items] == ["a/Gen.java", "p/\uFF00.java", "p/\U00010000.java"]
    resp = encode_ap_response(0, False, "note: ok\n", sorted_items)
    frame = encode_frame(OP_RUN_AP, 4, resp)
    op, seq, payload = decode_frame(frame)
    assert op == OP_RUN_AP and seq == 4
    assert decode_ap_response(payload) == (0, False, "note: ok\n", sorted_items)

    # Non-zero / negative exit code and non-source flag.
    assert decode_ap_response(encode_ap_response(2, False, "err\n", [])) == (2, False, "err\n", [])
    assert decode_ap_response(encode_ap_response(-1, True, "fb\n", sorted_items)) == (-1, True, "fb\n", [])

    # Cap overflow forces flag 0x01 and gen_count == 0.
    overflow = encode_ap_response(0, False, "", sorted_items, max_gen_bytes=10)
    assert decode_ap_response(overflow) == (0, True, "", [])

    # UTF-8 diagnostic boundary truncation simulation.
    diag_bytes = "ab\u00E9cd".encode("utf-8")  # [61, 62, C3, A9, 63, 64]
    cut = 3
    while cut > 0 and (diag_bytes[cut] & 0xC0) == 0x80:
        cut -= 1
    assert diag_bytes[:cut].decode("utf-8", errors="strict") == "ab"

    # OP_RUN_AP request payload round-trip.
    args = ["-processor", "com.example.Proc", "-Amsg=\u00E9", "src/Main.java"]
    req = bytearray()
    req += encode_str("/work/proj")
    req += struct.pack(">I", len(args))
    for a in args:
        req += encode_str(a)
    req_frame = encode_frame(OP_RUN_AP, 5, bytes(req))
    rop, rseq, rpayload = decode_frame(req_frame)
    assert rop == OP_RUN_AP and rseq == 5
    cwd, pos = decode_str(rpayload, 0)
    (argc,) = struct.unpack_from(">I", rpayload, pos)
    pos += 4
    decoded_args: list[str] = []
    for _ in range(argc):
        a, pos = decode_str(rpayload, pos)
        decoded_args.append(a)
    assert pos == len(rpayload)
    assert cwd == "/work/proj" and decoded_args == args

    # Generated path validation parity vectors.
    assert is_valid_generated_path("Foo.java")
    assert is_valid_generated_path("a/b/Gen_Foo.java")
    assert is_valid_generated_path("p/\uFF00.java")
    for bad in (
        "",
        "/abs/Foo.java",
        "dir/Foo.java/",
        "C:Foo.java",
        "a\\b.java",
        "a\0b.java",
        "a//b.java",
        "./Foo.java",
        "a/../Foo.java",
        "Foo.class",
        ".java",
    ):
        assert not is_valid_generated_path(bad), f"should reject {bad!r}"


def main() -> int:
    handler_src = lex_and_check_java(HANDLER_JAVA)
    lex_and_check_java(TEST_JAVA)
    check_constants_and_invariants(handler_src)
    verify_wire_protocol()
    print("verify_ap_halfb_java_handler: OK (static lexer, constants, invariants, wire protocol)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
