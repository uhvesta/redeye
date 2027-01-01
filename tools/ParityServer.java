import java.io.*;
import java.lang.reflect.*;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.zip.*;
import javax.tools.*;

/**
 * Warm JVM behind tools/parity.py: reference javac, ClassParity and program runs without a JVM start for each.
 * Request, one line on stdin:  ID \t COMMAND \t FIELD...        Answer on stdout:  ID \t BYTES \n PAYLOAD
 *   REF release proxy outJar file...   javac; answer: `ok` or `fail`, then javac's own output,
 *                                      then `MAIN class` and the RUN answer when a class has a main method
 *   CHECK redeyeJar refJar proxy code main  ClassParity lines, then the RUN answer of redeye's classes when main is not empty
 * RUN answer:  `RUN outcome base64(stdout)`; outcome is `0`, `1 exception` or `timeout`.
 * proxy=1: compile with --release <release> --enable-preview and ignore class file versions (stand-in for a release this JDK lacks).
 */
public final class ParityServer {
    static final long RUN_LIMIT_MS = 10_000;
    static final int OUT_LIMIT = 1 << 22;
    static final int MAX_MAJOR = 44 + Runtime.version().feature();
    static final PrintStream REAL_OUT = System.out;
    static final InheritableThreadLocal<ByteArrayOutputStream> CAPTURE = new InheritableThreadLocal<>();

    static final class Tee extends OutputStream {
        @Override public void write(int b) { write(new byte[] {(byte) b}, 0, 1); }
        @Override public void write(byte[] b, int o, int n) {
            var c = CAPTURE.get();
            if (c == null) return;
            if (c.size() > OUT_LIMIT) throw new IllegalStateException("too much output");
            c.write(b, o, n);
        }
    }

    public static void main(String[] a) throws Exception {
        System.setOut(new PrintStream(new Tee(), true, StandardCharsets.UTF_8));
        var pool = Executors.newFixedThreadPool(Integer.parseInt(a[0]), r -> { var t = new Thread(null, r, "w", 64L << 20); t.setDaemon(true); return t; });
        var in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        for (String line; (line = in.readLine()) != null; ) {
            String[] f = line.split("\t", -1);
            pool.execute(() -> {
                String r;
                try { r = f[1].equals("REF") ? ref(f) : check(f); }
                catch (Throwable t) { var w = new StringWriter(); t.printStackTrace(new PrintWriter(w)); r = "INTERNAL " + w; }
                byte[] b = r.getBytes(StandardCharsets.UTF_8);
                synchronized (REAL_OUT) {
                    REAL_OUT.print(f[0] + "\t" + b.length + "\n");
                    REAL_OUT.write(b, 0, b.length);
                    REAL_OUT.flush();
                }
            });
        }
        Runtime.getRuntime().halt(0);
    }

    static String ref(String[] f) throws Exception {
        String release = f[2]; boolean proxy = f[3].equals("1"); Path out = Path.of(f[4]);
        var files = Arrays.asList(f).subList(5, f.length);
        var javac = ToolProvider.getSystemJavaCompiler();
        var text = new StringWriter();
        var sb = new StringBuilder();
        Path dir = Files.createTempDirectory(out.getParent(), "ref");
        boolean ok;
        try (var fm = javac.getStandardFileManager(null, Locale.ROOT, StandardCharsets.UTF_8)) {
            var opts = new ArrayList<>(List.of("--release", release, "-d", dir.toString()));
            if (proxy) opts.add("--enable-preview");
            ok = javac.getTask(text, fm, null, opts, null, fm.getJavaFileObjectsFromStrings(files)).call();
        }
        sb.append(ok ? "ok\n" : "fail\n");
        sb.append(text);
        var classes = ClassParity.read(dir);
        try (var w = Files.walk(dir)) { for (Path p : (Iterable<Path>) w.sorted(Comparator.reverseOrder())::iterator) Files.delete(p); }
        if (!ok) return sb.toString();
        try (var z = new ZipOutputStream(Files.newOutputStream(out))) {
            for (var e : classes.entrySet()) { z.putNextEntry(new ZipEntry(e.getKey())); z.write(e.getValue()); z.closeEntry(); }
        }
        if (proxy) classes.replaceAll((k, v) -> version(v));
        String stem = Path.of(files.get(0)).getFileName().toString().replace(".java", "");
        String main = "";
        var loader = new ClassParity.Loader(classes, new URL[0]);
        for (String n : classes.keySet()) {
            if (n.contains("-info") || n.contains("$")) continue;
            String c = n.substring(0, n.length() - 6).replace('/', '.');
            if (mainOf(loader.loadClass(c)) != null && (main.isEmpty() || c.endsWith(stem))) main = c;
        }
        if (!main.isEmpty()) {
            String one = run(classes, main), two = run(classes, main);
            sb.append("MAIN ").append(main).append('\n').append(one);
            if (!one.equals(two)) sb.append("UNSTABLE\n");
        }
        return sb.toString();
    }

    static String check(String[] f) throws Exception {
        boolean proxy = f[4].equals("1");
        var mine = ClassParity.read(Path.of(f[2]));
        var ref = ClassParity.read(Path.of(f[3]));
        if (proxy) { mine.replaceAll((k, v) -> version(v)); ref.replaceAll((k, v) -> version(v)); }
        var sb = new StringBuilder();
        String sum = ClassParity.compare(mine, ref, new URL[0], !proxy, f[5].equals("1"), s -> sb.append(s).append('\n'));
        sb.append(sum).append('\n');
        if (!f[6].isEmpty()) sb.append(run(mine, f[6]));
        return sb.toString();
    }

    /** Lets this JVM load a class of a newer release or a preview class: same instructions, capped at MAX_MAJOR.0. */
    static byte[] version(byte[] b) {
        int major = (b[6] & 255) << 8 | b[7] & 255;
        b[4] = b[5] = 0;
        if (major > MAX_MAJOR) { b[6] = (byte) (MAX_MAJOR >>> 8); b[7] = (byte) MAX_MAJOR; }
        return b;
    }

    static Method mainOf(Class<?> c) {
        for (Class<?>[] p : new Class<?>[][] {{String[].class}, {}})
            for (Class<?> k = c; k != null && k != Object.class; k = k.getSuperclass())
                try {
                    Method m = k.getDeclaredMethod("main", p);
                    int mods = m.getModifiers();
                    if (m.getReturnType() == void.class && !Modifier.isPrivate(mods) && !Modifier.isAbstract(mods)
                            && (Modifier.isStatic(mods) || !Modifier.isAbstract(c.getModifiers()))) return m;
                } catch (NoSuchMethodException | LinkageError e) { }
        return null;
    }

    static String run(Map<String, byte[]> classes, String main) throws Exception {
        var out = new ByteArrayOutputStream();
        var outcome = new String[1];
        var loader = new ClassParity.Loader(classes, new URL[0]);
        loader.setDefaultAssertionStatus(true);
        var t = new Thread(null, () -> {
            CAPTURE.set(out);
            try {
                Class<?> c = Class.forName(main, true, loader);
                Method m = mainOf(c);
                if (m == null) { outcome[0] = "1 no main method"; return; }
                m.setAccessible(true);
                Object self = null;
                if (!Modifier.isStatic(m.getModifiers())) {
                    var k = c.getDeclaredConstructor();
                    k.setAccessible(true);
                    self = k.newInstance();
                }
                m.invoke(self, m.getParameterCount() == 0 ? new Object[0] : new Object[] {new String[0]});
                outcome[0] = "0";
            } catch (Throwable e) {
                Throwable c = e instanceof InvocationTargetException && e.getCause() != null ? e.getCause() : e;
                outcome[0] = "1 " + String.valueOf(c).replace('\n', ' ').replace('\r', ' ');
            }
        }, "run", 4L << 20);
        t.setDaemon(true);
        t.start();
        t.join(RUN_LIMIT_MS);
        String o = outcome[0] == null ? "timeout" : outcome[0];
        byte[] bytes = out.toByteArray();
        return "RUN\t" + o.replace('\t', ' ') + "\t" + Base64.getEncoder().encodeToString(bytes) + "\n";
    }
}
