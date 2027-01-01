import java.io.ByteArrayOutputStream;
import java.io.DataOutputStream;
import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;

/**
 * Standalone, zero-dependency unit tests for {@link ApHalfBHandler}.
 *
 * <p>Java 8-25+ compatible (no JUnit, no lambdas, no {@code var}). Run with:
 * {@code javac ap/helper/ApHalfBHandler.java ap/helper/ApHalfBHandlerTest.java && java -cp ap/helper ApHalfBHandlerTest}
 */
public final class ApHalfBHandlerTest {
    private static int passed = 0;

    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError("FAIL: " + msg);
        }
        passed++;
    }

    private static void checkEquals(Object expected, Object actual, String msg) {
        if (expected == null ? actual != null : !expected.equals(actual)) {
            throw new AssertionError("FAIL: " + msg + " (expected=" + expected + ", actual=" + actual + ")");
        }
        passed++;
    }

    private static void checkThrowsIo(IoAction action, String msg) {
        try {
            action.run();
        } catch (IOException expected) {
            passed++;
            return;
        }
        throw new AssertionError("FAIL: expected IOException: " + msg);
    }

    private interface IoAction {
        void run() throws IOException;
    }

    private static void testUtf8PathOrder() {
        check(ApHalfBHandler.UTF8_PATH_ORDER.compare("a/A.java", "a/B.java") < 0, "ascii order");
        check(ApHalfBHandler.UTF8_PATH_ORDER.compare("a.java", "a/b.java") < 0, "prefix order");
        check(ApHalfBHandler.UTF8_PATH_ORDER.compare("same/X.java", "same/X.java") == 0, "equal order");

        // U+FF00 (UTF-8 EF BC 80) must sort BEFORE U+10000 (UTF-8 F0 90 80 80).
        // Java String.compareTo (UTF-16) sorts surrogate D800 BEFORE FF00.
        String bmpHigh = "p/\uFF00.java";
        String supp = "p/\uD800\uDC00.java";
        check(bmpHigh.compareTo(supp) > 0, "precondition: UTF-16 order differs");
        check(ApHalfBHandler.UTF8_PATH_ORDER.compare(bmpHigh, supp) < 0, "UTF-8 order puts U+FF00 before U+10000");
        check(ApHalfBHandler.UTF8_PATH_ORDER.compare(supp, bmpHigh) > 0, "UTF-8 order antisymmetric");
    }

    private static void testIsValidGeneratedPath() {
        check(ApHalfBHandler.isValidGeneratedPath("Foo.java"), "simple java file");
        check(ApHalfBHandler.isValidGeneratedPath("a/b/Gen_Foo.java"), "nested java file");
        check(ApHalfBHandler.isValidGeneratedPath("pkg/\u00E9/Bar.java"), "valid utf8 path");
        check(ApHalfBHandler.isValidGeneratedPath("p/\uD800\uDC00.java"), "valid surrogate pair");

        check(!ApHalfBHandler.isValidGeneratedPath(null), "null rejected");
        check(!ApHalfBHandler.isValidGeneratedPath(""), "empty rejected");
        check(!ApHalfBHandler.isValidGeneratedPath("/abs/Foo.java"), "leading slash rejected");
        check(!ApHalfBHandler.isValidGeneratedPath("dir/Foo.java/"), "trailing slash rejected");
        check(!ApHalfBHandler.isValidGeneratedPath("C:Foo.java"), "drive prefix rejected");
        check(!ApHalfBHandler.isValidGeneratedPath("c:/Foo.java"), "lowercase drive prefix rejected");
        check(!ApHalfBHandler.isValidGeneratedPath("a\\b.java"), "backslash rejected");
        check(!ApHalfBHandler.isValidGeneratedPath("a\0b.java"), "NUL rejected");
        check(!ApHalfBHandler.isValidGeneratedPath("a//b.java"), "empty segment rejected");
        check(!ApHalfBHandler.isValidGeneratedPath("./Foo.java"), "dot segment rejected");
        check(!ApHalfBHandler.isValidGeneratedPath("a/./Foo.java"), "inner dot segment rejected");
        check(!ApHalfBHandler.isValidGeneratedPath("a/../Foo.java"), "dotdot segment rejected");
        check(!ApHalfBHandler.isValidGeneratedPath("Foo.class"), "non-java extension rejected");
        check(!ApHalfBHandler.isValidGeneratedPath(".java"), "empty basename rejected");
        check(!ApHalfBHandler.isValidGeneratedPath("a/.java"), "nested empty basename rejected");
        check(!ApHalfBHandler.isValidGeneratedPath("a/\uD800.java"), "unpaired high surrogate rejected");
        check(!ApHalfBHandler.isValidGeneratedPath("a/\uDC00.java"), "unpaired low surrogate rejected");
    }

    private static void testIsValidUtf8() {
        check(ApHalfBHandler.isValidUtf8(new byte[0]), "empty utf8 valid");
        check(ApHalfBHandler.isValidUtf8("hello world".getBytes(StandardCharsets.UTF_8)), "ascii valid");
        check(ApHalfBHandler.isValidUtf8("\u00E9\u4E2D\uD83D\uDE00".getBytes(StandardCharsets.UTF_8)), "multibyte valid");

        check(!ApHalfBHandler.isValidUtf8(null), "null invalid");
        check(!ApHalfBHandler.isValidUtf8(new byte[] { (byte) 0x80 }), "lone continuation invalid");
        check(!ApHalfBHandler.isValidUtf8(new byte[] { (byte) 0xC3 }), "truncated 2-byte invalid");
        check(!ApHalfBHandler.isValidUtf8(new byte[] { (byte) 0xC0, (byte) 0xAF }), "overlong slash invalid");
        check(!ApHalfBHandler.isValidUtf8(new byte[] { (byte) 0xED, (byte) 0xA0, (byte) 0x80 }), "surrogate half invalid");
        check(!ApHalfBHandler.isValidUtf8(new byte[] { (byte) 0xFF }), "invalid lead byte");
    }

    private static void testFrameAndRequestCodec() throws IOException {
        byte[] emptyPayload = new byte[0];
        byte[] emptyFrame = ApHalfBHandler.encodeFrame(ApHalfBHandler.OP_RUN_AP, 4, emptyPayload);
        checkEquals(Integer.valueOf(20), Integer.valueOf(emptyFrame.length), "min frame size 20 bytes");
        ApHalfBHandler.Frame decodedEmpty = ApHalfBHandler.decodeFrame(emptyFrame);
        checkEquals(Short.valueOf(ApHalfBHandler.OP_RUN_AP), Short.valueOf(decodedEmpty.opcode), "frame opcode");
        checkEquals(Integer.valueOf(4), Integer.valueOf(decodedEmpty.seq), "frame seq");
        checkEquals(Integer.valueOf(0), Integer.valueOf(decodedEmpty.payload.length), "frame empty payload");

        final byte[] badChecksum = emptyFrame.clone();
        badChecksum[badChecksum.length - 1] ^= 0x01;
        checkThrowsIo(new IoAction() {
            @Override
            public void run() throws IOException {
                ApHalfBHandler.decodeFrame(badChecksum);
            }
        }, "corrupted checksum");

        final byte[] badMagic = emptyFrame.clone();
        badMagic[0] = 0;
        checkThrowsIo(new IoAction() {
            @Override
            public void run() throws IOException {
                ApHalfBHandler.decodeFrame(badMagic);
            }
        }, "bad magic");

        final byte[] badVersion = emptyFrame.clone();
        badVersion[5] = 2;
        checkThrowsIo(new IoAction() {
            @Override
            public void run() throws IOException {
                ApHalfBHandler.decodeFrame(badVersion);
            }
        }, "bad version");

        List<String> args = Arrays.asList("-processor", "com.example.Proc", "-Amsg=\u00E9", "src/A.java");
        byte[] reqPayload = ApHalfBHandler.encodeRequestPayload("/work/proj", args);
        byte[] reqFrame = ApHalfBHandler.encodeFrame(ApHalfBHandler.OP_RUN_AP, 5, reqPayload);
        ApHalfBHandler.Frame decodedFrame = ApHalfBHandler.decodeFrame(reqFrame);
        ApHalfBHandler.DecodedRequest req = ApHalfBHandler.decodeRequestPayload(decodedFrame.payload);
        checkEquals("/work/proj", req.cwd, "req cwd round-trip");
        checkEquals(args, req.args, "req args round-trip");

        final byte[] trailing = Arrays.copyOf(reqPayload, reqPayload.length + 1);
        checkThrowsIo(new IoAction() {
            @Override
            public void run() throws IOException {
                ApHalfBHandler.decodeRequestPayload(trailing);
            }
        }, "trailing bytes in request");

        ByteArrayOutputStream badReqBos = new ByteArrayOutputStream();
        DataOutputStream badReqDos = new DataOutputStream(badReqBos);
        badReqDos.writeInt(1);
        badReqDos.writeByte(0xFF);
        badReqDos.writeInt(0);
        badReqDos.flush();
        final byte[] badUtf8Req = badReqBos.toByteArray();
        checkThrowsIo(new IoAction() {
            @Override
            public void run() throws IOException {
                ApHalfBHandler.decodeRequestPayload(badUtf8Req);
            }
        }, "invalid utf8 in request cwd");
    }

    private static void testResponseCodecAndCaps() throws IOException {
        byte[] minResp = ApHalfBHandler.encodeApRunError(0, false, "");
        checkEquals(Integer.valueOf(ApHalfBHandler.AP_MIN_RESP_PAYLOAD_BYTES),
            Integer.valueOf(minResp.length), "min response is 13 bytes");
        ApHalfBHandler.ApRunResponse decodedMin = ApHalfBHandler.decodeApRunResponse(minResp);
        checkEquals(Integer.valueOf(0), Integer.valueOf(decodedMin.exitCode), "min exit code");
        check(!decodedMin.hasNonSourceOutputs, "min nonSource false");
        checkEquals("", decodedMin.diagnostics, "min diagnostics empty");
        checkEquals(Integer.valueOf(0), Integer.valueOf(decodedMin.generated.size()), "min gen count");

        List<byte[]> paths = Arrays.asList(
            "a/Gen.java".getBytes(StandardCharsets.UTF_8),
            "b/\u00E9.java".getBytes(StandardCharsets.UTF_8));
        List<byte[]> contents = Arrays.asList(
            "class Gen {}\n".getBytes(StandardCharsets.UTF_8),
            "// \uD83D\uDE00\nclass E {}\n".getBytes(StandardCharsets.UTF_8));
        byte[] multiResp = ApHalfBHandler.encodeApRunResponse(0, false, "note: ok\n", paths, contents);
        ApHalfBHandler.ApRunResponse decodedMulti = ApHalfBHandler.decodeApRunResponse(multiResp);
        checkEquals(Integer.valueOf(2), Integer.valueOf(decodedMulti.generated.size()), "multi gen count");
        checkEquals("note: ok\n", decodedMulti.diagnostics, "multi diag");
        check(Arrays.equals(paths.get(1), decodedMulti.generated.get(1).pathUtf8), "multi path bytes");
        check(Arrays.equals(contents.get(1), decodedMulti.generated.get(1).contentUtf8), "multi content bytes");

        // hasNonSource = true forces gen_count = 0.
        byte[] nonSourceResp = ApHalfBHandler.encodeApRunResponse(0, true, "fallback", paths, contents);
        ApHalfBHandler.ApRunResponse decodedNs = ApHalfBHandler.decodeApRunResponse(nonSourceResp);
        check(decodedNs.hasNonSourceOutputs, "nonSource flag preserved");
        checkEquals(Integer.valueOf(0), Integer.valueOf(decodedNs.generated.size()), "nonSource clears gen");

        // Content cap overflow forces AP_FLAG_NON_SOURCE_OUTPUT and gen_count = 0.
        byte[] overflowResp = ApHalfBHandler.encodeApRunResponseWithCaps(
            0, false, "", paths, contents, 1024, 10L, 1024L);
        ApHalfBHandler.ApRunResponse decodedOverflow = ApHalfBHandler.decodeApRunResponse(overflowResp);
        check(decodedOverflow.hasNonSourceOutputs, "gen cap overflow sets flag");
        checkEquals(Integer.valueOf(0), Integer.valueOf(decodedOverflow.generated.size()), "gen cap clears gen");

        // Diagnostic UTF-8 truncation backs up off continuation bytes and sets non-source flag.
        String multibyteDiag = "ab\u00E9cd"; // bytes: [61, 62, C3, A9, 63, 64]
        byte[] truncResp = ApHalfBHandler.encodeApRunResponseWithCaps(
            0, false, multibyteDiag, paths, contents, 3, 1024L, 1024L);
        ApHalfBHandler.ApRunResponse decodedTrunc = ApHalfBHandler.decodeApRunResponse(truncResp);
        check(decodedTrunc.hasNonSourceOutputs, "diag truncation sets flag");
        check(decodedTrunc.diagnostics.startsWith("ab\nRedeyeHelper: diagnostics truncated\n"),
            "diag truncation preserves UTF-8 boundary");
        checkEquals(Integer.valueOf(0), Integer.valueOf(decodedTrunc.generated.size()), "diag truncation clears gen");

        final byte[] badFlags = minResp.clone();
        badFlags[4] = 0x02;
        checkThrowsIo(new IoAction() {
            @Override
            public void run() throws IOException {
                ApHalfBHandler.decodeApRunResponse(badFlags);
            }
        }, "reserved flag bit rejected");

        final byte[] trailingResp = Arrays.copyOf(minResp, minResp.length + 1);
        checkThrowsIo(new IoAction() {
            @Override
            public void run() throws IOException {
                ApHalfBHandler.decodeApRunResponse(trailingResp);
            }
        }, "trailing byte in response rejected");
    }

    private static void testResolveArgsAndPrepareApArgs() throws IOException {
        Path tmp = Files.createTempDirectory("redeye-ap-halfb-test-");
        try {
            Path missingD = tmp.resolve("out-d");
            Path missingS = tmp.resolve("out-s");
            Path missingH = tmp.resolve("out-h");
            List<String> raw = Arrays.asList(
                "-d", "out-d",
                "-s", "out-s",
                "-h", "out-h",
                "--processor-module-path=mods/a.jar" + File.pathSeparator + "mods/b.jar",
                "--patch-module", "m.core=patch/a",
                "--system", "none",
                "src/Main.java");
            List<String> resolved = ApHalfBHandler.resolveArgsForCwd(tmp.toString(), raw, false);
            check(!Files.exists(missingD), "F8: createOutDir=false must not create -d");
            check(!Files.exists(missingS), "F8: createOutDir=false must not create -s");
            check(!Files.exists(missingH), "F8: createOutDir=false must not create -h");
            check(resolved.contains("--system"), "--system preserved");
            check(resolved.contains("none"), "--system none not resolved as path");
            check(resolved.get(resolved.size() - 1).equals(tmp.resolve("src/Main.java").toString()),
                "source path resolved against cwd");

            // Missing -s returns exit code 2 without creating it.
            List<String> apOpts = new ArrayList<String>();
            List<File> srcs = new ArrayList<File>();
            byte[] missingSResp = ApHalfBHandler.prepareApArgs(resolved, apOpts, srcs);
            check(missingSResp != null, "missing -s triggers early return");
            ApHalfBHandler.ApRunResponse rMissingS = ApHalfBHandler.decodeApRunResponse(missingSResp);
            checkEquals(Integer.valueOf(2), Integer.valueOf(rMissingS.exitCode), "missing -s exit code 2");
            check(!rMissingS.hasNonSourceOutputs, "missing -s nonSource false");
            check(rMissingS.diagnostics.contains("directory not found"), "missing -s diagnostic");
            check(!Files.exists(missingS), "missing -s still does not exist");

            // Non-empty -s triggers clean fallback (exit 0, hasNonSource = true).
            Files.createDirectories(missingS);
            Files.write(missingS.resolve("Existing.java"), "class Existing {}\n".getBytes(StandardCharsets.UTF_8));
            apOpts.clear();
            srcs.clear();
            ApHalfBHandler.ApRunResponse rNonEmptyS =
                ApHalfBHandler.decodeApRunResponse(ApHalfBHandler.prepareApArgs(resolved, apOpts, srcs));
            checkEquals(Integer.valueOf(0), Integer.valueOf(rNonEmptyS.exitCode), "non-empty -s exit 0");
            check(rNonEmptyS.hasNonSourceOutputs, "non-empty -s fallback flag");

            // Empty -s + -proc:full + -proc:only -> stripped and exactly one -proc:only appended.
            ApHalfBHandler.deleteTreeQuietly(missingS.resolve("Existing.java"));
            List<String> cleanArgs = Arrays.asList(
                "-d", missingD.toString(),
                "-s", missingS.toString(),
                "-h", missingH.toString(),
                "-proc:full",
                "-proc:only",
                "-Akey=val",
                tmp.resolve("src/Main.java").toString());
            apOpts.clear();
            srcs.clear();
            check(ApHalfBHandler.prepareApArgs(cleanArgs, apOpts, srcs) == null, "clean args accepted");
            checkEquals(Arrays.asList("-Akey=val", "-proc:only"), apOpts, "stripped opts and single -proc:only");
            checkEquals(Integer.valueOf(1), Integer.valueOf(srcs.size()), "one source file collected");

            // Error & fallback option checks.
            checkEquals(Integer.valueOf(2), Integer.valueOf(
                ApHalfBHandler.decodeApRunResponse(
                    ApHalfBHandler.prepareApArgs(Collections.singletonList("-d"), new ArrayList<String>(), new ArrayList<File>())).exitCode),
                "dangling -d returns exit 2");
            checkEquals(Integer.valueOf(2), Integer.valueOf(
                ApHalfBHandler.decodeApRunResponse(
                    ApHalfBHandler.prepareApArgs(Arrays.asList("-proc:none", "A.java"), new ArrayList<String>(), new ArrayList<File>())).exitCode),
                "-proc:none returns exit 2");
            checkEquals(Integer.valueOf(2), Integer.valueOf(
                ApHalfBHandler.decodeApRunResponse(
                    ApHalfBHandler.prepareApArgs(Arrays.asList("-proc:weird", "A.java"), new ArrayList<String>(), new ArrayList<File>())).exitCode),
                "unknown -proc:* returns exit 2");
            checkEquals(Integer.valueOf(2), Integer.valueOf(
                ApHalfBHandler.decodeApRunResponse(
                    ApHalfBHandler.prepareApArgs(Arrays.asList("@args.txt", "A.java"), new ArrayList<String>(), new ArrayList<File>())).exitCode),
                "unexpanded @argfile returns exit 2");
            check(ApHalfBHandler.decodeApRunResponse(
                ApHalfBHandler.prepareApArgs(Arrays.asList("-Xstdout", "out.log", "A.java"), new ArrayList<String>(), new ArrayList<File>())).hasNonSourceOutputs,
                "-Xstdout triggers clean fallback");
            check(ApHalfBHandler.decodeApRunResponse(
                ApHalfBHandler.prepareApArgs(Collections.singletonList("com.example.Binary"), new ArrayList<String>(), new ArrayList<File>())).hasNonSourceOutputs,
                "non-.java positional triggers clean fallback");
            checkEquals(Integer.valueOf(2), Integer.valueOf(
                ApHalfBHandler.decodeApRunResponse(
                    ApHalfBHandler.prepareApArgs(Collections.singletonList("-g"), new ArrayList<String>(), new ArrayList<File>())).exitCode),
                "no source files returns exit 2");
        } finally {
            ApHalfBHandler.deleteTreeQuietly(tmp);
            ApHalfBHandler.deleteTreeQuietly(null);
        }
    }

    private static void testCollectGeneratedJava() throws IOException {
        Path genDir = Files.createTempDirectory("redeye-ap-gen-test-");
        try {
            Path sub = genDir.resolve("p");
            Files.createDirectories(sub);
            Files.write(sub.resolve("\uD800\uDC00.java"), "class S {}\n".getBytes(StandardCharsets.UTF_8));
            Files.write(sub.resolve("\uFF00.java"), "class B {}\n".getBytes(StandardCharsets.UTF_8));

            check(ApHalfBHandler.hasAnyFile(genDir), "hasAnyFile detects generated files");
            check(!ApHalfBHandler.hasNonJavaOrInvalidEntry(genDir), "only valid .java files");

            List<byte[]> paths = new ArrayList<byte[]>();
            List<byte[]> contents = new ArrayList<byte[]>();
            check(!ApHalfBHandler.collectGeneratedJava(genDir, paths, contents), "collect succeeds");
            checkEquals(Integer.valueOf(2), Integer.valueOf(paths.size()), "collected 2 files");
            checkEquals("p/\uFF00.java", new String(paths.get(0), StandardCharsets.UTF_8), "UTF8_PATH_ORDER first");
            checkEquals("p/\uD800\uDC00.java", new String(paths.get(1), StandardCharsets.UTF_8), "UTF8_PATH_ORDER second");

            // Invalid UTF-8 triggers non-source fallback and clears outputs.
            Path badUtf8 = sub.resolve("Bad.java");
            Files.write(badUtf8, new byte[] { (byte) 0xFF, (byte) 0xFE });
            paths.clear();
            contents.clear();
            check(ApHalfBHandler.collectGeneratedJava(genDir, paths, contents), "invalid utf8 triggers fallback");
            checkEquals(Integer.valueOf(0), Integer.valueOf(paths.size()), "fallback clears paths");
            Files.deleteIfExists(badUtf8);

            // Non-.java resource file triggers fallback.
            Files.write(sub.resolve("service.txt"), "impl\n".getBytes(StandardCharsets.UTF_8));
            check(ApHalfBHandler.hasNonJavaOrInvalidEntry(genDir), "non-.java detected");
            paths.clear();
            contents.clear();
            check(ApHalfBHandler.collectGeneratedJava(genDir, paths, contents), "non-.java triggers fallback");
        } finally {
            ApHalfBHandler.deleteTreeQuietly(genDir);
        }
        check(!Files.exists(genDir), "deleteTreeQuietly removes dir");
    }

    private static void testHandledRequestsCounterOnMalformedPayload() {
        final ApHalfBHandler handler = new ApHalfBHandler();
        checkEquals(Integer.valueOf(0), Integer.valueOf(handler.getHandledRequests()), "initial count 0");
        checkThrowsIo(new IoAction() {
            @Override
            public void run() throws IOException {
                handler.handleApPayload(new byte[] { 1, 2, 3 });
            }
        }, "short payload throws");
        checkEquals(Integer.valueOf(1), Integer.valueOf(handler.getHandledRequests()), "count incremented in finally");
    }

    public static void main(String[] args) throws Exception {
        testUtf8PathOrder();
        testIsValidGeneratedPath();
        testIsValidUtf8();
        testFrameAndRequestCodec();
        testResponseCodecAndCaps();
        testResolveArgsAndPrepareApArgs();
        testCollectGeneratedJava();
        testHandledRequestsCounterOnMalformedPayload();
        System.out.println("ApHalfBHandlerTest: " + passed + " checks passed");
    }
}
