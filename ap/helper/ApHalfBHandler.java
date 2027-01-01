import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.File;
import java.io.IOException;
import java.io.StringWriter;
import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.CharsetDecoder;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;
import java.nio.file.DirectoryStream;
import java.nio.file.FileVisitResult;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.SimpleFileVisitor;
import java.nio.file.attribute.BasicFileAttributes;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.regex.Pattern;
import javax.tools.JavaCompiler;
import javax.tools.JavaFileObject;
import javax.tools.StandardJavaFileManager;
import javax.tools.StandardLocation;
import javax.tools.ToolProvider;

/**
 * Self-contained Java 8-25+ handler for Redeye {@code OP_RUN_AP} ({@code -proc:only}) requests.
 *
 * <p>Uses only public {@code javax.tools} and JDK standard library APIs. Wire framing,
 * constants, path validation, UTF-8 byte ordering, and resource caps match:
 * <ul>
 *   <li>{@code ap/shm.blood} (SHM frame header + FNV-1a 32-bit checksum)</li>
 *   <li>{@code ap/run_ap_codec.blood} ({@code ApRunResult} payload + path validation)</li>
 *   <li>{@code ap/ap_halfb_core.blood} (argument sanitization + payload caps)</li>
 *   <li>{@code docs/ap-halfb-java-handler.md} (integration contract and invariants)</li>
 * </ul>
 *
 * <p>No {@code JavaCompiler}, {@code StandardJavaFileManager}, {@code Writer}, or temp
 * directory {@code Path} is cached across requests.
 */
public final class ApHalfBHandler {
    public static final int SHM_MAGIC = 0x52454441;
    public static final short SHM_VERSION = 1;
    public static final short OP_RUN_AP = 1;

    public static final byte AP_FLAG_NON_SOURCE_OUTPUT = 1;
    public static final int AP_MAX_REQ_ARGS = 1_000_000;
    public static final int AP_MIN_RESP_PAYLOAD_BYTES = 13;
    public static final int AP_MAX_GENERATED_BYTES = 32 * 1024 * 1024;
    public static final int AP_MAX_DIAG_BYTES = 16 * 1024 * 1024;
    public static final long AP_MAX_WIRE_PAYLOAD_BYTES = 60L * 1024L * 1024L;

    private static final int FNV1A_OFFSET_BASIS = 0x811C9DC5;
    private static final int FNV1A_PRIME = 0x01000193;
    private static final byte[] DIAG_TRUNCATED_SUFFIX =
        "\nRedeyeHelper: diagnostics truncated\n".getBytes(StandardCharsets.UTF_8);

    /**
     * Unsigned UTF-8 byte-order comparator matching {@code halfb_utf8_bytes_lt} in
     * {@code ap/ap_halfb_core.blood}. Unlike {@link String#compareTo(String)} (UTF-16
     * code-unit order), this preserves true Unicode code-point ordering across BMP and
     * supplementary planes (for example, {@code U+FF00} sorts before {@code U+10000}).
     */
    public static final Comparator<String> UTF8_PATH_ORDER = new Comparator<String>() {
        @Override
        public int compare(String a, String b) {
            byte[] ba = a.getBytes(StandardCharsets.UTF_8);
            byte[] bb = b.getBytes(StandardCharsets.UTF_8);
            int min = Math.min(ba.length, bb.length);
            for (int i = 0; i < min; i++) {
                int va = ba[i] & 0xFF;
                int vb = bb[i] & 0xFF;
                if (va != vb) {
                    return va - vb;
                }
            }
            return ba.length - bb.length;
        }
    };

    /** Parsed SHM wire frame matching {@code ShmFrame} in {@code ap/shm.blood}. */
    public static final class Frame {
        public final short opcode;
        public final int seq;
        public final byte[] payload;

        public Frame(short opcode, int seq, byte[] payload) {
            this.opcode = opcode;
            this.seq = seq;
            this.payload = payload;
        }
    }

    /** Decoded {@code OP_RUN_AP} request payload. */
    public static final class DecodedRequest {
        public final String cwd;
        public final List<String> args;

        public DecodedRequest(String cwd, List<String> args) {
            this.cwd = cwd;
            this.args = args;
        }
    }

    /** Single generated Java source file returned in an {@code ApRunResult}. */
    public static final class GeneratedFile {
        public final byte[] pathUtf8;
        public final byte[] contentUtf8;

        public GeneratedFile(byte[] pathUtf8, byte[] contentUtf8) {
            this.pathUtf8 = pathUtf8;
            this.contentUtf8 = contentUtf8;
        }
    }

    /** Decoded {@code ApRunResult} response payload matching {@code ap/run_ap_codec.blood}. */
    public static final class ApRunResponse {
        public final int exitCode;
        public final boolean hasNonSourceOutputs;
        public final String diagnostics;
        public final List<GeneratedFile> generated;

        public ApRunResponse(
                int exitCode,
                boolean hasNonSourceOutputs,
                String diagnostics,
                List<GeneratedFile> generated) {
            this.exitCode = exitCode;
            this.hasNonSourceOutputs = hasNonSourceOutputs;
            this.diagnostics = diagnostics;
            this.generated = generated;
        }
    }

    private int handledRequests = 0;

    /** Returns the number of {@code OP_RUN_AP} requests processed by this handler instance. */
    public int getHandledRequests() {
        return handledRequests;
    }

    /** Computes the FNV-1a 32-bit checksum over {@code data[off .. off + len)}. */
    public static int frameChecksum(byte[] data, int off, int len) {
        int h = FNV1A_OFFSET_BASIS;
        for (int i = off; i < off + len; i++) {
            h ^= (data[i] & 0xFF);
            h *= FNV1A_PRIME;
        }
        return h;
    }

    /** Encodes a binary SHM frame matching {@code encode_frame} in {@code ap/shm.blood}. */
    public static byte[] encodeFrame(short opcode, int seq, byte[] payload) throws IOException {
        int plen = payload == null ? 0 : payload.length;
        ByteArrayOutputStream frameBuf = new ByteArrayOutputStream(16 + plen + 4);
        DataOutputStream dos = new DataOutputStream(frameBuf);
        dos.writeInt(SHM_MAGIC);
        dos.writeShort(SHM_VERSION);
        dos.writeShort(opcode);
        dos.writeInt(seq);
        dos.writeInt(plen);
        if (plen > 0) {
            dos.write(payload);
        }
        dos.flush();
        byte[] raw = frameBuf.toByteArray();
        int csum = frameChecksum(raw, 0, raw.length);
        dos.writeInt(csum);
        dos.flush();
        return frameBuf.toByteArray();
    }

    /**
     * Decodes and validates a binary SHM frame matching {@code decode_frame} in
     * {@code ap/shm.blood} and the 60 MiB {@code OP_RUN_AP} wire payload limit.
     */
    public static Frame decodeFrame(byte[] frameBytes) throws IOException {
        if (frameBytes == null || frameBytes.length < 20) {
            throw new IOException("frame too short");
        }
        DataInputStream dis = new DataInputStream(new ByteArrayInputStream(frameBytes));
        int magic = dis.readInt();
        if (magic != SHM_MAGIC) {
            throw new IOException("invalid SHM_MAGIC: 0x" + Integer.toHexString(magic));
        }
        short version = dis.readShort();
        if (version != SHM_VERSION) {
            throw new IOException("unsupported SHM_VERSION: " + version);
        }
        short opcode = dis.readShort();
        int seq = dis.readInt();
        int payloadLen = dis.readInt();
        if (payloadLen < 0 || payloadLen > AP_MAX_WIRE_PAYLOAD_BYTES) {
            throw new IOException("invalid payload length: " + payloadLen);
        }
        long expectedTotal = 16L + payloadLen + 4L;
        if (frameBytes.length != expectedTotal) {
            throw new IOException(
                "frame length mismatch: got " + frameBytes.length + ", expected " + expectedTotal);
        }
        int actualChecksum = frameChecksum(frameBytes, 0, 16 + payloadLen);
        byte[] payload = new byte[payloadLen];
        dis.readFully(payload);
        int expectedChecksum = dis.readInt();
        if (actualChecksum != expectedChecksum) {
            throw new IOException("frame checksum mismatch");
        }
        return new Frame(opcode, seq, payload);
    }

    /** Encodes an {@code OP_RUN_AP} request payload: {@code [cwd][argc][arg...]}. */
    public static byte[] encodeRequestPayload(String cwd, List<String> args) throws IOException {
        if (args == null) {
            throw new IllegalArgumentException("args must not be null");
        }
        if (args.size() > AP_MAX_REQ_ARGS) {
            throw new IllegalArgumentException("argc exceeds limit: " + args.size());
        }
        ByteArrayOutputStream bos = new ByteArrayOutputStream();
        DataOutputStream dos = new DataOutputStream(bos);
        byte[] cwdBytes = (cwd == null ? "" : cwd).getBytes(StandardCharsets.UTF_8);
        dos.writeInt(cwdBytes.length);
        dos.write(cwdBytes);
        dos.writeInt(args.size());
        for (int i = 0; i < args.size(); i++) {
            String arg = args.get(i);
            byte[] ab = (arg == null ? "" : arg).getBytes(StandardCharsets.UTF_8);
            dos.writeInt(ab.length);
            dos.write(ab);
        }
        dos.flush();
        byte[] out = bos.toByteArray();
        if (out.length > AP_MAX_WIRE_PAYLOAD_BYTES) {
            throw new IOException("OP_RUN_AP request payload exceeds wire cap");
        }
        return out;
    }

    /** Strictly decodes an {@code OP_RUN_AP} request payload with UTF-8 and trailing-byte checks. */
    public static DecodedRequest decodeRequestPayload(byte[] payload) throws IOException {
        if (payload == null || payload.length < 8) {
            throw new IOException("OP_RUN_AP request payload too short");
        }
        if (payload.length > AP_MAX_WIRE_PAYLOAD_BYTES) {
            throw new IOException("OP_RUN_AP request payload exceeds wire cap");
        }
        DataInputStream dis = new DataInputStream(new ByteArrayInputStream(payload));
        String cwd = readUtf8Strict(dis);
        if (dis.available() < 4) {
            throw new IOException("truncated argc in OP_RUN_AP payload");
        }
        int argc = dis.readInt();
        if (argc < 0 || argc > AP_MAX_REQ_ARGS) {
            throw new IOException("invalid argc: " + argc);
        }
        int remaining = dis.available();
        if (argc > remaining / 4) {
            throw new IOException("OP_RUN_AP argc exceeds remaining bytes");
        }
        List<String> args = new ArrayList<String>(Math.min(argc, 256));
        for (int i = 0; i < argc; i++) {
            args.add(readUtf8Strict(dis));
        }
        if (dis.available() != 0) {
            throw new IOException("trailing bytes in OP_RUN_AP payload: " + dis.available());
        }
        return new DecodedRequest(cwd, args);
    }

    /** Encodes an error or fallback {@code ApRunResult} with zero generated sources. */
    public static byte[] encodeApRunError(int exitCode, boolean hasNonSource, String diagnostics)
            throws IOException {
        return encodeApRunResponse(
            exitCode,
            hasNonSource,
            diagnostics,
            Collections.<byte[]>emptyList(),
            Collections.<byte[]>emptyList());
    }

    /** Encodes an {@code ApRunResult} payload using default wire/content/diagnostic caps. */
    public static byte[] encodeApRunResponse(
            int exitCode,
            boolean hasNonSource,
            String diagnostics,
            List<byte[]> genPaths,
            List<byte[]> genContents) throws IOException {
        return encodeApRunResponseWithCaps(
            exitCode,
            hasNonSource,
            diagnostics,
            genPaths,
            genContents,
            AP_MAX_DIAG_BYTES,
            AP_MAX_GENERATED_BYTES,
            AP_MAX_WIRE_PAYLOAD_BYTES);
    }

    static byte[] encodeApRunResponseWithCaps(
            int exitCode,
            boolean hasNonSource,
            String diagnostics,
            List<byte[]> genPaths,
            List<byte[]> genContents,
            int maxDiagBytes,
            long maxGenBytes,
            long maxWireBytes) throws IOException {
        if (genPaths.size() != genContents.size()) {
            throw new IllegalArgumentException("genPaths and genContents size mismatch");
        }
        if (maxDiagBytes < 0 || maxGenBytes < 0 || maxWireBytes < 0) {
            throw new IllegalArgumentException("caps must be non-negative");
        }
        byte[] diagBytes = (diagnostics == null ? "" : diagnostics).getBytes(StandardCharsets.UTF_8);
        boolean nonSource = hasNonSource;
        if (diagBytes.length > maxDiagBytes) {
            int cut = maxDiagBytes;
            while (cut > 0 && (diagBytes[cut] & 0xC0) == 0x80) {
                cut--;
            }
            byte[] truncated = new byte[cut + DIAG_TRUNCATED_SUFFIX.length];
            System.arraycopy(diagBytes, 0, truncated, 0, cut);
            System.arraycopy(DIAG_TRUNCATED_SUFFIX, 0, truncated, cut, DIAG_TRUNCATED_SUFFIX.length);
            diagBytes = truncated;
            nonSource = true;
        }

        long totalGenBytes = 0L;
        long totalWireBytes = 4L + 1L + 4L + diagBytes.length + 4L;
        boolean emitGenerated = !nonSource;
        if (emitGenerated) {
            for (int i = 0; i < genPaths.size(); i++) {
                int plen = genPaths.get(i).length;
                int clen = genContents.get(i).length;
                if (clen > maxGenBytes || totalGenBytes > maxGenBytes - clen) {
                    nonSource = true;
                    emitGenerated = false;
                    break;
                }
                long entryWire = 8L + plen + clen;
                if (entryWire > maxWireBytes || totalWireBytes > maxWireBytes - entryWire) {
                    nonSource = true;
                    emitGenerated = false;
                    break;
                }
                totalGenBytes += clen;
                totalWireBytes += entryWire;
            }
        }

        long rawAlloc = emitGenerated ? totalWireBytes : (13L + diagBytes.length);
        int allocSize = (int) Math.min(rawAlloc, 1024L * 1024L);
        ByteArrayOutputStream bos = new ByteArrayOutputStream(allocSize);
        DataOutputStream dos = new DataOutputStream(bos);
        dos.writeInt(exitCode);
        dos.writeByte(nonSource ? AP_FLAG_NON_SOURCE_OUTPUT : 0);
        dos.writeInt(diagBytes.length);
        dos.write(diagBytes);
        if (!emitGenerated) {
            dos.writeInt(0);
        } else {
            dos.writeInt(genPaths.size());
            for (int i = 0; i < genPaths.size(); i++) {
                byte[] p = genPaths.get(i);
                byte[] c = genContents.get(i);
                dos.writeInt(p.length);
                dos.write(p);
                dos.writeInt(c.length);
                dos.write(c);
            }
        }
        dos.flush();
        return bos.toByteArray();
    }

    /** Decodes and validates an {@code ApRunResult} payload using the default 32 MiB cap. */
    public static ApRunResponse decodeApRunResponse(byte[] payload) throws IOException {
        return decodeApRunResponseWithCap(payload, AP_MAX_GENERATED_BYTES);
    }

    static ApRunResponse decodeApRunResponseWithCap(byte[] payload, long maxGenBytes) throws IOException {
        if (payload == null || payload.length < AP_MIN_RESP_PAYLOAD_BYTES) {
            throw new IOException("ap run result too short");
        }
        DataInputStream dis = new DataInputStream(new ByteArrayInputStream(payload));
        int exitCode = dis.readInt();
        int flags = dis.readUnsignedByte();
        if ((flags & ~AP_FLAG_NON_SOURCE_OUTPUT) != 0) {
            throw new IOException("unexpected flag bits in ap run result: 0x" + Integer.toHexString(flags));
        }
        boolean hasNonSource = (flags & AP_FLAG_NON_SOURCE_OUTPUT) != 0;
        String diagnostics = readUtf8Strict(dis);
        if (dis.available() < 4) {
            throw new IOException("truncated gen_count in ap run result");
        }
        int genCountRaw = dis.readInt();
        if (genCountRaw < 0) {
            throw new IOException("negative generated count: " + genCountRaw);
        }
        long genCount = genCountRaw;
        if (genCount > dis.available() / 8L) {
            throw new IOException("generated count exceeds remaining bytes");
        }
        if (hasNonSource && genCount != 0) {
            throw new IOException("non-zero generated count with non-source flag set");
        }
        List<GeneratedFile> generated = new ArrayList<GeneratedFile>((int) Math.min(genCount, 256L));
        long totalGenBytes = 0L;
        for (long i = 0; i < genCount; i++) {
            byte[] pathBytes = readLengthPrefixedBytes(dis);
            String pathStr = decodeUtf8Strict(pathBytes);
            if (!isValidGeneratedPath(pathStr)) {
                throw new IOException("invalid generated source path: " + pathStr);
            }
            byte[] contentBytes = readLengthPrefixedBytes(dis);
            if (contentBytes.length > maxGenBytes || totalGenBytes > maxGenBytes - contentBytes.length) {
                throw new IOException("generated payload exceeds " + maxGenBytes + " byte cap");
            }
            decodeUtf8Strict(contentBytes);
            totalGenBytes += contentBytes.length;
            generated.add(new GeneratedFile(pathBytes, contentBytes));
        }
        if (dis.available() != 0) {
            throw new IOException("trailing bytes in ap run result: " + dis.available());
        }
        return new ApRunResponse(exitCode, hasNonSource, diagnostics, generated);
    }

    private static byte[] readLengthPrefixedBytes(DataInputStream dis) throws IOException {
        if (dis.available() < 4) {
            throw new IOException("truncated length prefix");
        }
        int len = dis.readInt();
        if (len < 0 || len > dis.available()) {
            throw new IOException("invalid or truncated byte slice length: " + len);
        }
        byte[] buf = new byte[len];
        dis.readFully(buf);
        return buf;
    }

    private static String readUtf8Strict(DataInputStream dis) throws IOException {
        return decodeUtf8Strict(readLengthPrefixedBytes(dis));
    }

    /** Decodes raw bytes as strict UTF-8, throwing on malformed or unmappable input. */
    public static String decodeUtf8Strict(byte[] raw) throws IOException {
        CharsetDecoder decoder = StandardCharsets.UTF_8.newDecoder();
        decoder.onMalformedInput(CodingErrorAction.REPORT);
        decoder.onUnmappableCharacter(CodingErrorAction.REPORT);
        try {
            return decoder.decode(ByteBuffer.wrap(raw)).toString();
        } catch (CharacterCodingException e) {
            throw new IOException("invalid utf8 byte sequence", e);
        }
    }

    /** Returns {@code true} iff {@code raw} is valid strict UTF-8. */
    public static boolean isValidUtf8(byte[] raw) {
        if (raw == null) {
            return false;
        }
        try {
            decodeUtf8Strict(raw);
            return true;
        } catch (IOException e) {
            return false;
        }
    }

    private static boolean isAsciiAlpha(char c) {
        return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z');
    }

    /** Normalizes a relative {@link Path} using forward-slash separators. */
    public static String normalizeRelPath(Path rel) {
        StringBuilder sb = new StringBuilder();
        int count = rel.getNameCount();
        for (int i = 0; i < count; i++) {
            if (i > 0) {
                sb.append('/');
            }
            sb.append(rel.getName(i).toString());
        }
        return sb.toString();
    }

    /**
     * Validates a normalized generated {@code .java} path for exact parity with
     * {@code validate_generated_path} in {@code ap/run_ap_codec.blood}.
     */
    public static boolean isValidGeneratedPath(String path) {
        if (path == null || path.isEmpty()) {
            return false;
        }
        if (path.startsWith("/") || path.endsWith("/")) {
            return false;
        }
        if (path.length() >= 2 && isAsciiAlpha(path.charAt(0)) && path.charAt(1) == ':') {
            return false;
        }
        for (int i = 0; i < path.length(); i++) {
            char c = path.charAt(i);
            if (c == '\0' || c == '\\') {
                return false;
            }
            if (Character.isHighSurrogate(c)) {
                if (i + 1 >= path.length() || !Character.isLowSurrogate(path.charAt(i + 1))) {
                    return false;
                }
                i++;
            } else if (Character.isLowSurrogate(c)) {
                return false;
            }
        }
        String[] parts = path.split("/", -1);
        for (int i = 0; i < parts.length; i++) {
            String seg = parts[i];
            if (seg.isEmpty() || ".".equals(seg) || "..".equals(seg)) {
                return false;
            }
        }
        String last = parts[parts.length - 1];
        return last.endsWith(".java") && last.length() > 5;
    }

    /** Returns {@code true} only if {@code dir} can be opened and has zero entries. */
    public static boolean isDirectoryEmpty(Path dir) {
        try (DirectoryStream<Path> ds = Files.newDirectoryStream(dir)) {
            return !ds.iterator().hasNext();
        } catch (IOException e) {
            return false;
        }
    }

    /** Returns {@code true} if {@code dir} contains any file, symlink, or unreadable entry. */
    public static boolean hasAnyFile(Path dir) {
        final boolean[] found = new boolean[] { false };
        try {
            Files.walkFileTree(dir, new SimpleFileVisitor<Path>() {
                @Override
                public FileVisitResult visitFile(Path file, BasicFileAttributes attrs) {
                    found[0] = true;
                    return FileVisitResult.TERMINATE;
                }

                @Override
                public FileVisitResult visitFileFailed(Path file, IOException exc) {
                    found[0] = true;
                    return FileVisitResult.TERMINATE;
                }
            });
        } catch (IOException e) {
            return true;
        }
        return found[0];
    }

    /** Returns {@code true} if {@code genDir} contains symlinks, non-regular files, or invalid paths. */
    public static boolean hasNonJavaOrInvalidEntry(final Path genDir) {
        final boolean[] bad = new boolean[] { false };
        try {
            Files.walkFileTree(genDir, new SimpleFileVisitor<Path>() {
                @Override
                public FileVisitResult visitFile(Path file, BasicFileAttributes attrs) {
                    if (attrs.isSymbolicLink() || !attrs.isRegularFile()) {
                        bad[0] = true;
                        return FileVisitResult.TERMINATE;
                    }
                    String norm = normalizeRelPath(genDir.relativize(file));
                    if (!isValidGeneratedPath(norm)) {
                        bad[0] = true;
                        return FileVisitResult.TERMINATE;
                    }
                    return FileVisitResult.CONTINUE;
                }

                @Override
                public FileVisitResult visitFileFailed(Path file, IOException exc) {
                    bad[0] = true;
                    return FileVisitResult.TERMINATE;
                }
            });
        } catch (IOException e) {
            return true;
        }
        return bad[0];
    }

    /**
     * Walks {@code genDir} in {@link #UTF8_PATH_ORDER}, validates every entry and its UTF-8
     * bytes, and enforces the 32 MiB generated content cap.
     *
     * @return {@code true} if any non-source/invalid/oversized entry was detected (outputs cleared)
     */
    public static boolean collectGeneratedJava(
            final Path genDir,
            List<byte[]> genPaths,
            List<byte[]> genContents) {
        return collectGeneratedJavaWithCap(genDir, genPaths, genContents, AP_MAX_GENERATED_BYTES);
    }

    static boolean collectGeneratedJavaWithCap(
            final Path genDir,
            List<byte[]> genPaths,
            List<byte[]> genContents,
            long maxGenBytes) {
        final Map<String, Path> sorted = new TreeMap<String, Path>(UTF8_PATH_ORDER);
        final boolean[] nonSource = new boolean[] { false };
        try {
            Files.walkFileTree(genDir, new SimpleFileVisitor<Path>() {
                @Override
                public FileVisitResult visitFile(Path file, BasicFileAttributes attrs) {
                    if (attrs.isSymbolicLink() || !attrs.isRegularFile()) {
                        nonSource[0] = true;
                        return FileVisitResult.TERMINATE;
                    }
                    String norm = normalizeRelPath(genDir.relativize(file));
                    if (!isValidGeneratedPath(norm)) {
                        nonSource[0] = true;
                        return FileVisitResult.TERMINATE;
                    }
                    if (sorted.put(norm, file) != null) {
                        nonSource[0] = true;
                        return FileVisitResult.TERMINATE;
                    }
                    return FileVisitResult.CONTINUE;
                }

                @Override
                public FileVisitResult visitFileFailed(Path file, IOException exc) {
                    nonSource[0] = true;
                    return FileVisitResult.TERMINATE;
                }
            });
        } catch (IOException e) {
            return true;
        }
        if (nonSource[0]) {
            return true;
        }

        long totalGenBytes = 0L;
        for (Map.Entry<String, Path> entry : sorted.entrySet()) {
            Path file = entry.getValue();
            try {
                long fsize = Files.size(file);
                if (fsize > maxGenBytes || totalGenBytes > maxGenBytes - fsize) {
                    genPaths.clear();
                    genContents.clear();
                    return true;
                }
                byte[] raw = Files.readAllBytes(file);
                if (raw.length > maxGenBytes || totalGenBytes > maxGenBytes - raw.length) {
                    genPaths.clear();
                    genContents.clear();
                    return true;
                }
                if (!isValidUtf8(raw)) {
                    genPaths.clear();
                    genContents.clear();
                    return true;
                }
                byte[] pathBytes = entry.getKey().getBytes(StandardCharsets.UTF_8);
                totalGenBytes += raw.length;
                genPaths.add(pathBytes);
                genContents.add(raw);
            } catch (IOException e) {
                genPaths.clear();
                genContents.clear();
                return true;
            }
        }
        return false;
    }

    /** Deletes {@code root} recursively without following symlinks, ignoring per-entry errors. */
    public static void deleteTreeQuietly(Path root) {
        if (root == null) {
            return;
        }
        try {
            if (!Files.exists(root, LinkOption.NOFOLLOW_LINKS)) {
                return;
            }
            Files.walkFileTree(root, new SimpleFileVisitor<Path>() {
                @Override
                public FileVisitResult visitFile(Path file, BasicFileAttributes attrs) {
                    try {
                        Files.deleteIfExists(file);
                    } catch (IOException ignored) {
                    }
                    return FileVisitResult.CONTINUE;
                }

                @Override
                public FileVisitResult visitFileFailed(Path file, IOException exc) {
                    try {
                        Files.deleteIfExists(file);
                    } catch (IOException ignored) {
                    }
                    return FileVisitResult.CONTINUE;
                }

                @Override
                public FileVisitResult postVisitDirectory(Path dir, IOException exc) {
                    try {
                        Files.deleteIfExists(dir);
                    } catch (IOException ignored) {
                    }
                    return FileVisitResult.CONTINUE;
                }
            });
        } catch (IOException ignored) {
        }
    }

    public static boolean isSinglePathOpt(String a) {
        return "-d".equals(a) || "-s".equals(a) || "-h".equals(a);
    }

    public static boolean isPathListOpt(String a) {
        return "-cp".equals(a)
            || "-classpath".equals(a)
            || "--class-path".equals(a)
            || "-processorpath".equals(a)
            || "--processor-path".equals(a)
            || "--processor-module-path".equals(a)
            || "-p".equals(a)
            || "--module-path".equals(a)
            || "-sourcepath".equals(a)
            || "--source-path".equals(a)
            || "--upgrade-module-path".equals(a);
    }

    public static boolean takesValueOpt(String a) {
        return "--release".equals(a)
            || "-source".equals(a)
            || "--source".equals(a)
            || "-target".equals(a)
            || "--target".equals(a)
            || "-processor".equals(a)
            || "-encoding".equals(a)
            || "-Xmaxerrs".equals(a)
            || "-Xmaxwarns".equals(a)
            || "-Xbootclasspath".equals(a)
            || "-extdirs".equals(a)
            || "-endorseddirs".equals(a)
            || "--module-source-path".equals(a)
            || "--add-exports".equals(a)
            || "--add-opens".equals(a)
            || "--add-reads".equals(a)
            || "--add-modules".equals(a)
            || "--limit-modules".equals(a)
            || "--system".equals(a)
            || "--default-module-for-created-files".equals(a)
            || "-Xstdout".equals(a);
    }

    private static String resolveSinglePath(File base, String p) {
        if (p == null || p.isEmpty()) {
            return p;
        }
        File f = new File(p);
        if (f.isAbsolute()) {
            return p;
        }
        return new File(base, p).getPath();
    }

    private static String resolvePathList(File base, String list) {
        if (list == null || list.isEmpty()) {
            return list;
        }
        String sep = File.pathSeparator;
        String[] parts = list.split(Pattern.quote(sep), -1);
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < parts.length; i++) {
            if (i > 0) {
                sb.append(sep);
            }
            sb.append(resolveSinglePath(base, parts[i]));
        }
        return sb.toString();
    }

    private static String resolveModulePathSpec(File base, String spec) {
        int eq = spec.indexOf('=');
        if (eq > 0 && eq + 1 < spec.length()) {
            return spec.substring(0, eq + 1) + resolvePathList(base, spec.substring(eq + 1));
        }
        return resolvePathList(base, spec);
    }

    /**
     * Resolves relative paths against {@code cwd}. Enforces invariant F8: {@code mkdirs()} is
     * only called for {@code -d} when {@code createOutDir} is {@code true}, never for {@code -s}
     * or {@code -h}.
     */
    public static List<String> resolveArgsForCwd(String cwd, List<String> args, boolean createOutDir) {
        if (cwd == null || cwd.isEmpty()) {
            return new ArrayList<String>(args);
        }
        File base = new File(cwd);
        List<String> out = new ArrayList<String>(args.size());
        int i = 0;
        boolean afterDoubleDash = false;
        while (i < args.size()) {
            String a = args.get(i);
            if (afterDoubleDash) {
                out.add(resolveSinglePath(base, a));
                i++;
            } else if ("--".equals(a)) {
                out.add(a);
                afterDoubleDash = true;
                i++;
            } else if (isSinglePathOpt(a) && i + 1 < args.size()) {
                String resolved = resolveSinglePath(base, args.get(i + 1));
                if (createOutDir && "-d".equals(a)) {
                    new File(resolved).mkdirs();
                }
                out.add(a);
                out.add(resolved);
                i += 2;
            } else if (isPathListOpt(a) && i + 1 < args.size()) {
                out.add(a);
                out.add(resolvePathList(base, args.get(i + 1)));
                i += 2;
            } else if ("--patch-module".equals(a) && i + 1 < args.size()) {
                out.add(a);
                out.add(resolveModulePathSpec(base, args.get(i + 1)));
                i += 2;
            } else if ("--module-source-path".equals(a) && i + 1 < args.size()) {
                out.add(a);
                out.add(resolveModulePathSpec(base, args.get(i + 1)));
                i += 2;
            } else if ("--system".equals(a) && i + 1 < args.size()) {
                String sysVal = args.get(i + 1);
                out.add(a);
                out.add("none".equals(sysVal) ? sysVal : resolveSinglePath(base, sysVal));
                i += 2;
            } else if (takesValueOpt(a) && i + 1 < args.size()) {
                out.add(a);
                out.add(args.get(i + 1));
                i += 2;
            } else if (a.startsWith("--class-path=")) {
                out.add("--class-path=" + resolvePathList(base, a.substring(13)));
                i++;
            } else if (a.startsWith("--processor-path=")) {
                out.add("--processor-path=" + resolvePathList(base, a.substring(17)));
                i++;
            } else if (a.startsWith("--processor-module-path=")) {
                out.add("--processor-module-path=" + resolvePathList(base, a.substring(24)));
                i++;
            } else if (a.startsWith("--module-path=")) {
                out.add("--module-path=" + resolvePathList(base, a.substring(14)));
                i++;
            } else if (a.startsWith("--source-path=")) {
                out.add("--source-path=" + resolvePathList(base, a.substring(14)));
                i++;
            } else if (a.startsWith("--upgrade-module-path=")) {
                out.add("--upgrade-module-path=" + resolvePathList(base, a.substring(22)));
                i++;
            } else if (a.startsWith("--patch-module=")) {
                out.add("--patch-module=" + resolveModulePathSpec(base, a.substring(15)));
                i++;
            } else if (a.startsWith("--module-source-path=")) {
                out.add("--module-source-path=" + resolveModulePathSpec(base, a.substring(21)));
                i++;
            } else if (a.startsWith("--system=")) {
                String sysVal = a.substring(9);
                out.add("--system=" + ("none".equals(sysVal) ? sysVal : resolveSinglePath(base, sysVal)));
                i++;
            } else if (a.startsWith("@") && a.length() > 1) {
                out.add("@" + resolveSinglePath(base, a.substring(1)));
                i++;
            } else if (!a.startsWith("-")) {
                out.add(resolveSinglePath(base, a));
                i++;
            } else {
                out.add(a);
                i++;
            }
        }
        return out;
    }

    /**
     * Validates and partitions resolved arguments for an {@code OP_RUN_AP} ({@code -proc:only})
     * run. Strips {@code -d}, {@code -s}, {@code -h}, {@code -proc:full}, and duplicate
     * {@code -proc:only}, then appends exactly one {@code -proc:only}.
     *
     * @return {@code null} on success, or an encoded {@code ApRunResult} error/fallback payload
     */
    public static byte[] prepareApArgs(
            List<String> resolved,
            List<String> outApOpts,
            List<File> outSourceFiles) throws IOException {
        int idx = 0;
        boolean afterDoubleDash = false;
        while (idx < resolved.size()) {
            String a = resolved.get(idx);
            if (afterDoubleDash) {
                if (!a.endsWith(".java")) {
                    return encodeApRunError(0, true, "");
                }
                outSourceFiles.add(new File(a));
                idx++;
            } else if ("--".equals(a)) {
                afterDoubleDash = true;
                idx++;
            } else if ("-d".equals(a) || "-h".equals(a)) {
                if (idx + 1 >= resolved.size()) {
                    return encodeApRunError(2, false, "RedeyeHelper: missing argument for " + a + "\n");
                }
                idx += 2;
            } else if ("-s".equals(a)) {
                if (idx + 1 >= resolved.size()) {
                    return encodeApRunError(2, false, "RedeyeHelper: missing argument for -s\n");
                }
                String sPath = resolved.get(idx + 1);
                File sDir = new File(sPath);
                if (!sDir.isDirectory()) {
                    return encodeApRunError(2, false, "RedeyeHelper: directory not found: " + sPath + "\n");
                }
                if (!isDirectoryEmpty(sDir.toPath())) {
                    return encodeApRunError(0, true, "");
                }
                idx += 2;
            } else if ("-Xstdout".equals(a)) {
                return encodeApRunError(0, true, "");
            } else if ("-proc:none".equals(a)) {
                return encodeApRunError(2, false, "RedeyeHelper: -proc:none is unsupported for OP_RUN_AP\n");
            } else if ("-proc:full".equals(a) || "-proc:only".equals(a)) {
                idx++;
            } else if (a.startsWith("-proc:")) {
                return encodeApRunError(2, false, "RedeyeHelper: invalid annotation processing mode: " + a + "\n");
            } else if (a.startsWith("@") && a.length() > 1) {
                return encodeApRunError(2, false, "RedeyeHelper: unexpanded @argfile in OP_RUN_AP: " + a + "\n");
            } else if (isSinglePathOpt(a)
                    || isPathListOpt(a)
                    || "--patch-module".equals(a)
                    || takesValueOpt(a)) {
                if (idx + 1 >= resolved.size()) {
                    return encodeApRunError(2, false, "RedeyeHelper: missing argument for " + a + "\n");
                }
                outApOpts.add(a);
                outApOpts.add(resolved.get(idx + 1));
                idx += 2;
            } else if (a.startsWith("-")) {
                outApOpts.add(a);
                idx++;
            } else {
                if (!a.endsWith(".java")) {
                    return encodeApRunError(0, true, "");
                }
                outSourceFiles.add(new File(a));
                idx++;
            }
        }
        if (outSourceFiles.isEmpty()) {
            return encodeApRunError(2, false, "RedeyeHelper: no source files provided for OP_RUN_AP\n");
        }
        outApOpts.add("-proc:only");
        return null;
    }

    /**
     * Executes an isolated {@code -proc:only} annotation-processing pass via
     * {@link ToolProvider#getSystemJavaCompiler()} and encodes the {@code ApRunResult} payload.
     */
    public synchronized byte[] runApOnly(String cwd, List<String> args) throws IOException {
        JavaCompiler compiler = ToolProvider.getSystemJavaCompiler();
        if (compiler == null) {
            return encodeApRunError(2, false, "RedeyeHelper: ToolProvider.getSystemJavaCompiler() unavailable\n");
        }

        List<String> resolved = resolveArgsForCwd(cwd, args, false);
        List<String> apOpts = new ArrayList<String>(resolved.size() + 1);
        List<File> sourceFiles = new ArrayList<File>();
        byte[] early = prepareApArgs(resolved, apOpts, sourceFiles);
        if (early != null) {
            return early;
        }

        Path apGenDir = Files.createTempDirectory("redeye-ap-gen-");
        Path apOutDir = null;
        try {
            apOutDir = Files.createTempDirectory("redeye-ap-out-");
            StandardJavaFileManager fm = compiler.getStandardFileManager(null, null, StandardCharsets.UTF_8);
            if (fm == null) {
                return encodeApRunError(2, false, "RedeyeHelper: StandardJavaFileManager unavailable\n");
            }

            StringWriter diagWriter = new StringWriter();
            int exitCode = 2;
            try {
                fm.setLocation(StandardLocation.SOURCE_OUTPUT, Collections.singletonList(apGenDir.toFile()));
                fm.setLocation(StandardLocation.CLASS_OUTPUT, Collections.singletonList(apOutDir.toFile()));
                Iterable<? extends JavaFileObject> units = fm.getJavaFileObjectsFromFiles(sourceFiles);
                JavaCompiler.CompilationTask task = compiler.getTask(
                    diagWriter, fm, null, apOpts, null, units);
                Boolean ok = task.call();
                exitCode = Boolean.TRUE.equals(ok) ? 0 : 1;
            } catch (IllegalArgumentException e) {
                String msg = e.getMessage();
                diagWriter.write("RedeyeHelper: " + (msg != null ? msg : e.getClass().getName()) + "\n");
                exitCode = 2;
            } catch (RuntimeException e) {
                String msg = e.getMessage();
                diagWriter.write("RedeyeHelper: " + e.getClass().getName() + (msg != null ? ": " + msg : "") + "\n");
                exitCode = 2;
            } finally {
                try {
                    fm.close();
                } catch (IOException e) {
                    String msg = e.getMessage();
                    diagWriter.write("RedeyeHelper: failed to close file manager"
                        + (msg != null ? ": " + msg : "") + "\n");
                    if (exitCode == 0) {
                        exitCode = 2;
                    }
                }
            }
            diagWriter.flush();

            boolean hasNonSource = hasAnyFile(apOutDir);
            List<byte[]> genPaths = new ArrayList<byte[]>();
            List<byte[]> genContents = new ArrayList<byte[]>();
            if (!hasNonSource && exitCode == 0) {
                hasNonSource = collectGeneratedJava(apGenDir, genPaths, genContents);
                if (hasNonSource) {
                    genPaths.clear();
                    genContents.clear();
                }
            } else if (!hasNonSource) {
                hasNonSource = hasNonJavaOrInvalidEntry(apGenDir);
            }

            return encodeApRunResponse(exitCode, hasNonSource, diagWriter.toString(), genPaths, genContents);
        } finally {
            deleteTreeQuietly(apOutDir);
            deleteTreeQuietly(apGenDir);
        }
    }

    /**
     * Decodes an {@code OP_RUN_AP} request payload, executes {@link #runApOnly(String, List)},
     * and increments {@link #getHandledRequests()} in a {@code finally} block on every request.
     */
    public byte[] handleApPayload(byte[] payload) throws IOException {
        try {
            DecodedRequest req = decodeRequestPayload(payload);
            return runApOnly(req.cwd, req.args);
        } finally {
            handledRequests++;
        }
    }
}
