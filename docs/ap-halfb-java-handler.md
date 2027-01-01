# `RedeyeHelper` `OP_RUN_AP` (`-proc:only`) Java Handler Draft (Half B, PR B1)

Status: **Pure-authoring draft** (uncompiled/unrun; `ap/helper_java.blood` intentionally left untouched to avoid merge conflicts before Wave 2/3 merges).
Base branch: `work/merge` (`c483b53`).
References:
- Implementation spec: `ad588d1:docs/ap-halfb-impl-spec.md` (§3.1, §4 PR B1 item 2)
- Wire codec & validator: `124fa040:ap/run_ap_codec.blood`
- Post-Wave-2/3 helper baseline: `8b28385:ap/helper_java.blood` (FNV-1a header+payload checksum, `synchronized getOrCreateLoader`, `argc` bounds, `try-with-resources`) and `31261b4:ap/helper_java.blood` (JDK 8–25 option predicates, `resolveEqualsOpt`, `resolveSystemValue`, `resolveModuleSpecPath`)

API & Compatibility Constraints:
- Uses **only** public `javax.tools` and `javax.annotation.processing` APIs (`ToolProvider.getSystemJavaCompiler()`, `StandardJavaFileManager`, `StandardLocation.SOURCE_OUTPUT`, `StandardLocation.CLASS_OUTPUT`, `JavaCompiler.CompilationTask`) plus JDK 8+ `java.io` / `java.nio` / `java.util`.
- Java 8–25+ compatible: no `var`, no `Files.readString`, no `List.of`, no `Path.of`, no lambdas (matches existing `RedeyeHelper` style).
- Do not cache `JavaCompiler`, `StandardJavaFileManager`, `Writer`, or temp `Path` values across requests.

---

## 1. Wire Format Contract (Byte-for-Byte Match)

### 1.1 Request Payload (`OP_RUN_AP = 1`)

Reuses the existing live helper request encoding in `ap/live.blood`:

```text
[cwd: u32 BE len + utf8][argc: u32 BE]([arg: u32 BE len + utf8]) * argc
```

Wrapped in the standard SHM frame (`ap/shm.blood`):

```text
[magic: u32 BE = 0x52454441][version: u16 BE = 1][opcode: u16 BE = 1][seq: u32 BE][payload_len: u32 BE][payload: bytes][checksum: u32 BE (FNV-1a 32-bit)]
```

### 1.2 Response Payload (`ApRunResult` in `124fa040:ap/run_ap_codec.blood`)

```text
[exit_code: i32 BE]
[flags: u8]
[diagnostics: u32 BE len + utf8]
[gen_count: u32 BE]
([path: u32 BE len + utf8][content: u32 BE len + utf8]) * gen_count
```

| Field | Blood (`ap/run_ap_codec.blood`) | Java (`RedeyeHelper`) | Notes |
|---|---|---|---|
| `exit_code` | `i32` big-endian (`codec_push_u32_be`) | `dos.writeInt(exitCode)` | `0` (`Boolean.TRUE`), `1` (`Boolean.FALSE`), `2` (tool unavailable / invalid args / runtime exception) |
| `flags` | `u8`; bit `0x01` = `AP_FLAG_NON_SOURCE_OUTPUT` | `dos.writeByte(nonSource ? AP_FLAG_NON_SOURCE_OUTPUT : 0)` | Bits `1..7` must be `0` |
| `diagnostics` | `codec_push_str` (`u32 BE len + utf8`) | `dos.writeInt(diagBytes.length); dos.write(diagBytes)` | Valid UTF-8; safety-capped at `16 MiB` (sets `AP_FLAG_NON_SOURCE_OUTPUT` if truncated) |
| `gen_count` | `u32` big-endian (`0` on overflow) | `dos.writeInt(emitGenerated ? genPaths.size() : 0)` | Always `0` when `AP_FLAG_NON_SOURCE_OUTPUT` is set |
| `path` | `codec_push_str` (`u32 BE len + utf8`) | `dos.writeInt(p.length); dos.write(p)` | Normalized forward-slash relative `.java` path passing `isValidGeneratedPath` |
| `content` | `codec_push_str` (`u32 BE len + utf8`) | `dos.writeInt(c.length); dos.write(c)` | Original raw bytes verified via strict `CharsetDecoder` (`CodingErrorAction.REPORT`) |

Constants:
- `AP_FLAG_NON_SOURCE_OUTPUT = 1` (`u8 = 1`)
- `AP_MAX_GENERATED_BYTES = 33554432` (`32 * 1024 * 1024`, caps total generated `.java` content bytes — exact match to `124fa040:ap/run_ap_codec.blood`)
- `AP_MAX_DIAG_BYTES = 16 * 1024 * 1024` (defensive cap; truncates at a UTF-8 lead-byte boundary and sets `AP_FLAG_NON_SOURCE_OUTPUT` on runaway output)
- `AP_MAX_WIRE_PAYLOAD_BYTES = 60L * 1024L * 1024L` (secondary safety belt strictly looser than the `32 MiB` content cap, leaving `4 MiB` headroom below the `64 MiB` SHM frame limit)

Minimum encoded payload size: `4 + 1 + 4 + 0 + 4 = 13` bytes (`decode_ap_run_result_with_cap` checks `>= 9` before reading `diagnostics` and `gen_count`, then checks exact trailing-byte consumption).

---

## 2. Minimal Integration Edits in `ap/helper_java.blood` (Post-Wave-2/3)

Keep these edits separate until Wave 2/3 merges `8b28385` + `31261b4` into `work/merge`:

1. **Additional imports** (right after `import java.nio.charset.StandardCharsets;`):
   ```java
   import java.nio.charset.CharacterCodingException;
   import java.nio.charset.CharsetDecoder;
   import java.nio.charset.CodingErrorAction;
   import java.nio.file.attribute.BasicFileAttributes;
   ```

2. **Constants** (right after `RECYCLE_MAX_METASPACE_BYTES`):
   ```java
   private static final byte AP_FLAG_NON_SOURCE_OUTPUT = 1;
   private static final int AP_MAX_GENERATED_BYTES = 32 * 1024 * 1024;
   private static final int AP_MAX_DIAG_BYTES = 16 * 1024 * 1024;
   private static final long AP_MAX_WIRE_PAYLOAD_BYTES = 60L * 1024L * 1024L;
   ```

3. **F8 invariant in `resolveArgsForCwd`** (note: `31261b4:ap/helper_java.blood` line 228 still creates `"-s"` — fix it when applying PR B1):
   - Add a 3-arg overload `resolveArgsForCwd(String cwd, List<String> args, boolean createOutDir)`.
   - Keep the existing 2-arg `resolveArgsForCwd(String cwd, List<String> args)` delegating with `createOutDir = true`.
   - Change the `mkdirs()` line to:
     ```java
     if (createOutDir && "-d".equals(a)) { new File(resolved).mkdirs(); }
     ```
   - `OP_RUN_AP` calls `resolveArgsForCwd(cwd, args, false)`, so it **never** creates `-d`, `-s`, or `-h` directories on disk.

4. **Dispatch split in `runServer(...)`** (line 319 on `work/merge`, line 395 on `31261b4`):
   - Remove `|| opcode == OP_RUN_AP` from the full-compile fallback branch.
   - Add a dedicated branch:
     ```java
     } else if (opcode == OP_RUN_AP) {
         respPayload = handleApPayload(payload);
         writeFrame(out, opcode, seq, respPayload);
     ```

5. **Dispatch split in `runLoop(...)`** (line 366 on `work/merge`, line 446 on `31261b4`):
   - Remove `|| opcode == OP_RUN_AP` from the full-compile fallback branch.
   - Add a dedicated branch:
     ```java
     } else if (opcode == OP_RUN_AP) {
         if (payload.length >= 8) {
             respPayload = handleApPayload(payload);
         } else {
             handledRequests++;
             respPayload = encodeApRunError(
                 2,
                 true,
                 "RedeyeHelper: malformed OP_RUN_AP payload\n");
         }
     ```

6. **Keep existing invariants untouched**:
   - `headerAndPayloadChecksum(...)` verification in both `runServer(...)` and `runLoop(...)`
   - `synchronized getOrCreateLoader(...)` and `OP_CLEAR_CP`
   - Unified JDK 8–25 option predicates (`isSinglePathOpt`, `isPathListOpt`, `takesValueOpt`, `--patch-module`, `resolveEqualsOpt`, `resolveSystemValue`, `resolveModuleSpecPath`)
   - One-shot fallback and `combine_helper_output` on the full-compile path

---

## 3. Draft Java Methods for `RedeyeHelper`

The block below is pure Java 8+ using only `javax.tools`, `javax.annotation.processing`, and JDK standard library APIs. It references existing `RedeyeHelper` helpers (`readUtf8`, `resolveArgsForCwd`, `isSinglePathOpt`, `isPathListOpt`, `takesValueOpt`, `handledRequests`) with no external dependencies.

```java
    private static final Comparator<String> UTF8_PATH_ORDER = new Comparator<String>() {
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

    private static byte[] encodeApRunError(int exitCode, boolean hasNonSource, String diagnostics) throws IOException {
        return encodeApRunResponse(
            exitCode,
            hasNonSource,
            diagnostics,
            Collections.<byte[]>emptyList(),
            Collections.<byte[]>emptyList());
    }

    private static byte[] encodeApRunResponse(
            int exitCode,
            boolean hasNonSource,
            String diagnostics,
            List<byte[]> genPaths,
            List<byte[]> genContents) throws IOException {
        if (genPaths.size() != genContents.size()) {
            throw new IllegalArgumentException("genPaths and genContents size mismatch");
        }
        byte[] diagBytes = (diagnostics == null ? "" : diagnostics).getBytes(StandardCharsets.UTF_8);
        boolean nonSource = hasNonSource;
        if (diagBytes.length > AP_MAX_DIAG_BYTES) {
            int cut = AP_MAX_DIAG_BYTES;
            while (cut > 0 && (diagBytes[cut] & 0xC0) == 0x80) {
                cut--;
            }
            byte[] suffix = "\nRedeyeHelper: diagnostics truncated\n".getBytes(StandardCharsets.UTF_8);
            byte[] truncated = new byte[cut + suffix.length];
            System.arraycopy(diagBytes, 0, truncated, 0, cut);
            System.arraycopy(suffix, 0, truncated, cut, suffix.length);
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
                if (clen > AP_MAX_GENERATED_BYTES || totalGenBytes > AP_MAX_GENERATED_BYTES - clen) {
                    nonSource = true;
                    emitGenerated = false;
                    break;
                }
                long entryWire = 8L + plen + clen;
                if (entryWire > AP_MAX_WIRE_PAYLOAD_BYTES || totalWireBytes > AP_MAX_WIRE_PAYLOAD_BYTES - entryWire) {
                    nonSource = true;
                    emitGenerated = false;
                    break;
                }
                totalGenBytes += clen;
                totalWireBytes += entryWire;
            }
        }

        int allocSize = emitGenerated ? (int) totalWireBytes : (13 + diagBytes.length);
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

    private static boolean isValidUtf8(byte[] raw) {
        CharsetDecoder decoder = StandardCharsets.UTF_8.newDecoder();
        decoder.onMalformedInput(CodingErrorAction.REPORT);
        decoder.onUnmappableCharacter(CodingErrorAction.REPORT);
        try {
            decoder.decode(ByteBuffer.wrap(raw));
            return true;
        } catch (CharacterCodingException e) {
            return false;
        }
    }

    private static boolean isAsciiAlpha(char c) {
        return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z');
    }

    private static String normalizeRelPath(Path rel) {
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

    private static boolean isValidGeneratedPath(String path) {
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

    private static boolean isDirectoryEmpty(Path dir) {
        try (DirectoryStream<Path> ds = Files.newDirectoryStream(dir)) {
            return !ds.iterator().hasNext();
        } catch (IOException e) {
            return false;
        }
    }

    private static boolean hasAnyFile(Path dir) {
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

    private static boolean hasNonJavaOrInvalidEntry(final Path genDir) {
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

    private static boolean collectGeneratedJava(
            final Path genDir,
            List<byte[]> genPaths,
            List<byte[]> genContents) {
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
                if (fsize > AP_MAX_GENERATED_BYTES || totalGenBytes > AP_MAX_GENERATED_BYTES - fsize) {
                    genPaths.clear();
                    genContents.clear();
                    return true;
                }
                byte[] raw = Files.readAllBytes(file);
                if (raw.length > AP_MAX_GENERATED_BYTES || totalGenBytes > AP_MAX_GENERATED_BYTES - raw.length) {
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

    private static void deleteTreeQuietly(Path root) {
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
                    try { Files.deleteIfExists(file); } catch (IOException ignored) {}
                    return FileVisitResult.CONTINUE;
                }

                @Override
                public FileVisitResult visitFileFailed(Path file, IOException exc) {
                    try { Files.deleteIfExists(file); } catch (IOException ignored) {}
                    return FileVisitResult.CONTINUE;
                }

                @Override
                public FileVisitResult postVisitDirectory(Path dir, IOException exc) {
                    try { Files.deleteIfExists(dir); } catch (IOException ignored) {}
                    return FileVisitResult.CONTINUE;
                }
            });
        } catch (IOException ignored) {}
    }

    private synchronized byte[] runApOnlyPayload(String cwd, List<String> args) throws IOException {
        JavaCompiler compiler = ToolProvider.getSystemJavaCompiler();
        if (compiler == null) {
            return encodeApRunError(2, false, "RedeyeHelper: ToolProvider.getSystemJavaCompiler() unavailable\n");
        }

        List<String> resolved = resolveArgsForCwd(cwd, args, false);
        List<String> apOpts = new ArrayList<String>(resolved.size() + 1);
        List<File> sourceFiles = new ArrayList<File>();
        int idx = 0;
        while (idx < resolved.size()) {
            String a = resolved.get(idx);
            if ("-d".equals(a) || "-h".equals(a)) {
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
            } else if (isSinglePathOpt(a) || isPathListOpt(a) || "--patch-module".equals(a) || takesValueOpt(a)) {
                if (idx + 1 >= resolved.size()) {
                    return encodeApRunError(2, false, "RedeyeHelper: missing argument for " + a + "\n");
                }
                apOpts.add(a);
                apOpts.add(resolved.get(idx + 1));
                idx += 2;
            } else if (a.startsWith("-")) {
                apOpts.add(a);
                idx++;
            } else {
                if (!a.endsWith(".java")) {
                    return encodeApRunError(0, true, "");
                }
                sourceFiles.add(new File(a));
                idx++;
            }
        }
        if (sourceFiles.isEmpty()) {
            return encodeApRunError(2, false, "RedeyeHelper: no source files provided for OP_RUN_AP\n");
        }
        apOpts.add("-proc:only");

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

    private byte[] handleApPayload(byte[] payload) throws IOException {
        try {
            DataInputStream dis = new DataInputStream(new ByteArrayInputStream(payload));
            String cwd = readUtf8(dis);
            int argc = dis.readInt();
            if (argc < 0 || argc > 1_000_000) {
                throw new IOException("invalid argc: " + argc);
            }
            List<String> jargs = new ArrayList<String>(Math.min(argc, 256));
            for (int i = 0; i < argc; i++) {
                jargs.add(readUtf8(dis));
            }
            if (dis.available() != 0) {
                throw new IOException("trailing bytes in OP_RUN_AP payload: " + dis.available());
            }
            return runApOnlyPayload(cwd, jargs);
        } finally {
            handledRequests++;
        }
    }
```

---

## 4. Invariant & Edge-Case Checklist

- **F8 (`-s` directory creation):** `resolveArgsForCwd(cwd, args, false)` never calls `mkdirs()`. Missing or non-directory `-s` returns `exit_code = 2` (`"RedeyeHelper: directory not found: ..."`) so the driver falls back to the full compiler for exact missing-`-s` diagnostic parity.
- **Non-empty `-s`:** Detected via `DirectoryStream` with `try-with-resources`; returns `exit_code = 0`, `has_non_source_outputs = true`, `gen_count = 0` so the driver falls back cleanly without assuming whether processors inspect pre-existing files in `-s`.
- **Unreadable `-s`:** Treated conservatively as non-empty (`has_non_source_outputs = true`).
- **Dangling two-arg options (`-d`, `-s`, `-h`, `isSinglePathOpt`, `isPathListOpt`, `--patch-module`, `takesValueOpt`):** Return `exit_code = 2` with diagnostic message instead of throwing `IndexOutOfBoundsException`.
- **`-Xstdout` and non-`.java` positional arguments:** Return `exit_code = 0`, `has_non_source_outputs = true`, `gen_count = 0` (clean fallback, avoids dropped diagnostics or binary-class-name AP runs).
- **`-proc:*` handling:** `-proc:none` and unknown `-proc:*` return `exit_code = 2`; `-proc:full` and `-proc:only` are stripped and exactly one `-proc:only` is appended.
- **Unexpanded `@argfile`:** Returns `exit_code = 2` with diagnostic message.
- **Output isolation & `fm.close()` ordering:** `StandardLocation.SOURCE_OUTPUT` -> `apGenDir`, `StandardLocation.CLASS_OUTPUT` -> `apOutDir`. `fm.close()` always runs in the inner `finally` block **before** walking either output dir so buffered `Filer` streams are flushed.
- **Temp dir cleanup:** Outer `finally` calls `deleteTreeQuietly(apOutDir)` and `deleteTreeQuietly(apGenDir)` (safe if `apOutDir == null`, safe against symlinks via `LinkOption.NOFOLLOW_LINKS`, tolerates per-entry `IOException` via `visitFileFailed`).
- **Symlinks & special files:** Any symlink or non-regular file in `apGenDir` or any entry in `apOutDir` sets `has_non_source_outputs = true` and emits `gen_count = 0`.
- **Path validation parity with `124fa040:ap/run_ap_codec.blood`:** Rejects empty, leading/trailing `/`, `[A-Za-z]:` drive prefix, NUL, backslash, unpaired surrogates, empty/`.`/`..` segments, non-`.java` extension, and basename `".java"` (`length <= 5`). The Blood driver additionally enforces duplicate and `orig_sources` collision checks via `validate_generated_sources`.
- **Strict UTF-8 & 32 MiB cap:** Checks `Files.size(file)` *before* `Files.readAllBytes(file)` to avoid loading huge files into heap, re-checks `raw.length` *after* read to prevent races, validates bytes via `StandardCharsets.UTF_8.newDecoder()` with `CodingErrorAction.REPORT` for both malformed input and unmappable characters, accumulates total content size in `long` with overflow-safe subtraction against `AP_MAX_GENERATED_BYTES` (`33554432`), and sends validated raw bytes verbatim.
- **Deterministic ordering:** `TreeMap<String, Path>(UTF8_PATH_ORDER)` sorts generated entries by unsigned UTF-8 byte order (true Unicode code-point order).
- **Non-zero exit with non-source outputs:** Even when `exitCode != 0`, `hasAnyFile(apOutDir)` and `hasNonJavaOrInvalidEntry(apGenDir)` still report `has_non_source_outputs` accurately without wasting I/O reading `.java` contents.
- **Metaspace recycling:** `handledRequests++` runs in `handleApPayload`'s `finally` block on every request (including early bail and malformed payloads) so `shouldRecycle()` continues bounding metaspace.
- **Thread safety:** `runApOnlyPayload` is `synchronized` on `this`, matching the existing in-process full-compile method.
- **Note on `Messager` diagnostics with exit 0:** `task.call()` returns `Boolean.TRUE` when only `Kind.NOTE` / `Kind.WARNING` diagnostics are emitted; `diagnostics` are returned verbatim with `exit_code = 0` and `has_non_source_outputs = false`.

---

## 5. Planned Pure Unit-Test Checks (`ap/ap_tests.blood` on PR B1)

Once integrated into `ap/helper_java.blood`, add pure checks asserting the embedded `RedeyeHelper` source contains:
1. `OP_RUN_AP` dispatches to `handleApPayload(payload)` in both `runServer` and `runLoop` (no longer aliased with the full-compile fallback branch).
2. `StandardLocation.SOURCE_OUTPUT` and `StandardLocation.CLASS_OUTPUT` bindings.
3. `-proc:only` forcing and stripping of `-d`, `-s`, `-h`, `-proc:full`.
4. `resolveArgsForCwd` calls `mkdirs()` only when `createOutDir && "-d".equals(a)` (never for `"-s"`).
5. `encodeApRunResponse`, `AP_FLAG_NON_SOURCE_OUTPUT`, `AP_MAX_GENERATED_BYTES`, `CodingErrorAction.REPORT`, `fm.close()`, and `deleteTreeQuietly` cleanup in `finally`.

---

## 6. Pure-Authoring Verification

No compiler, `blood`, `redeye`, or build script was invoked for this draft. Static sanity verification is run via Python directly on the fenced Java block in this document:
- Balanced braces `{}`, parentheses `()`, and brackets `[]` (ignoring strings, char literals, and comments).
- Zero unterminated strings, char literals, or block comments; all string/char escapes valid.
- Byte-for-byte wire-layout simulation matching `124fa040:ap/run_ap_codec.blood` (`encode_ap_run_result_with_cap` / `decode_ap_run_result_with_cap`) across empty, multi-file, multi-byte UTF-8, `has_non_source_outputs`, non-zero `exit_code`, and cap-overflow cases.
- Java 8+ compatibility check (no `var`, `List.of`, `Path.of`, `Files.readString`, `Files.writeString`, or lambda arrows `->`).
- Hygiene scan ensuring zero forbidden strings or paths.

Full compilation and runtime parity verification (JDK 8–25, AutoValue, Dagger, `log4j-core-2.17.1` non-source fallback, missing/non-empty `-s`) belong to Wave 2/3 integration (PR B1 merge + PR B3).
