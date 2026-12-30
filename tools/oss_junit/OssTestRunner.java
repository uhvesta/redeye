import java.io.*;
import java.lang.reflect.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

/**
 * In-JVM half of tools/oss_junit_test.py: runs a list of test classes one by one and appends tab-separated events
 * to a file, so that the parent can survive hangs, crashes and System.exit.
 *
 *   discover MODE IN OUT                      keep the classes of IN that hold tests (JUnit 4 / 3 rules)
 *   run MODE CLASSES EVENTS START HANG SKIPS  run CLASSES[START..]
 *
 * Events (fields are escaped; a chain is the number of an earlier T event): T number chain | C class | P id ms | A id ms chain | F id ms chain | I id | K container chain
 *   | H id stack (hang: the JVM halts with 99) | D class ms | X id (System.exit) | Z
 */
public final class OssTestRunner {
  interface Driver {
    void run(Class<?> c, Set<String> skips) throws Throwable;
  }

  static Writer out;
  static volatile String curClass = "";
  static volatile String curTest;
  static volatile long curSince;
  static volatile Thread curThread;
  static volatile boolean finished;

  public static void main(String[] a) throws Throwable {
    if (a[0].equals("discover")) {
      discover(a[1], Path.of(a[2]), Path.of(a[3]));
      halt(0);
    }
    List<String> classes = Files.readAllLines(Path.of(a[2]));
    int start = Integer.parseInt(a[4]);
    long hangNs = (long) (Double.parseDouble(a[5]) * 1e9);
    Map<String, Set<String>> skips = new HashMap<>();
    for (String l : Files.readAllLines(Path.of(a[6]))) {
      String[] p = l.split("\t", 2);
      skips.computeIfAbsent(p[0], k -> new HashSet<>()).add(unesc(p[1]));
    }
    out = new BufferedWriter(new OutputStreamWriter(new FileOutputStream(a[3], true), StandardCharsets.UTF_8), 1 << 16);
    PrintStream so = new PrintStream(new Capped(System.out), true), se = new PrintStream(new Capped(System.err), true);
    System.setOut(so);
    System.setErr(se);
    if (a[1].equals("junit4")) noise = new String[] {"java.lang.reflect.", "jdk.internal.reflect.", "Oss", "org.junit.", "junit.framework."};
    curThread = Thread.currentThread();
    Thread dog = new Thread(() -> watch(hangNs), "oss-watchdog");
    dog.setDaemon(true);
    dog.setPriority(Thread.MAX_PRIORITY);
    dog.start();
    Runtime.getRuntime().addShutdownHook(new Thread(() -> {
      if (!finished) {
        emit("X", String.valueOf(curTest));
        flush();
      }
    }));
    Properties props = (Properties) System.getProperties().clone();
    Locale loc = Locale.getDefault();
    TimeZone tz = TimeZone.getDefault();
    ClassLoader cl = OssTestRunner.class.getClassLoader();
    Driver d = null;
    for (int i = start; i < classes.size(); i++) {
      String n = classes.get(i);
      curClass = n;
      curTest = "<class setup>";
      long t0 = curSince = System.nanoTime();
      emit("C", n);
      try {
        if (d == null) d = (Driver) Class.forName(a[1].equals("junit4") ? "OssJUnit4" : "OssPlatform").getDeclaredConstructor().newInstance();
        d.run(Class.forName(n, false, cl), skips.getOrDefault(n, Set.of()));
      } catch (Throwable t) {
        container("<class " + n + ">", t);
      }
      curTest = null;
      emit("D", n, ms(t0));
      flush();
      System.setProperties((Properties) props.clone());
      Locale.setDefault(loc);
      TimeZone.setDefault(tz);
      System.setOut(so);
      System.setErr(se);
      Thread.currentThread().setContextClassLoader(cl);
      Thread.interrupted();
    }
    emit("Z");
    flush();
    finished = true;
    halt(0);
  }

  static void halt(int rc) {
    System.out.flush();
    System.err.flush();
    Runtime.getRuntime().halt(rc);
  }

  static void watch(long hangNs) {
    while (true) {
      try {
        Thread.sleep(500);
      } catch (InterruptedException e) {
        // keep watching
      }
      flush();
      String t = curTest;
      long since = curSince;
      if (t != null && System.nanoTime() - since > hangNs && t == curTest && since == curSince) {
        StringBuilder sb = new StringBuilder();
        frames(sb, curThread.getStackTrace(), 60);
        emit("H", t, sb.toString());
        flush();
        halt(99);
      }
    }
  }

  // ---- events, called by the drivers

  static void started(String id) {
    curThread = Thread.currentThread();
    curTest = id;
    curSince = System.nanoTime();
  }

  /** kind: P, F, A. */
  static void ended(String kind, String id, Throwable t) {
    if (t == null) emit(kind, id, ms(curSince));
    else emit(kind, id, ms(curSince), ref(t));
    curTest = "<between tests>";
    curSince = System.nanoTime();
  }

  static void container(String id, Throwable t) {
    emit("K", id, ref(t));
  }

  static final Map<String, String> CHAINS = new HashMap<>();
  static int chains;

  /** Writes a chain once: a broken class can fail hundreds of thousands of tests in the same way. */
  static synchronized String ref(Throwable t) {
    String c = chain(t);
    String n = CHAINS.get(c);
    if (n == null) {
      n = Integer.toString(chains++);
      if (CHAINS.size() < 20_000) CHAINS.put(c, n);
      emit("T", n, c);
    }
    return n;
  }

  static String ms(long since) {
    return Long.toString((System.nanoTime() - since) / 1_000_000);
  }

  static synchronized void emit(String... f) {
    try {
      for (int i = 0; i < f.length; i++) {
        if (i > 0) out.write('\t');
        out.write(esc(f[i]));
      }
      out.write('\n');
    } catch (IOException e) {
      halt(98);
    }
  }

  static synchronized void flush() {
    try {
      out.flush();
    } catch (IOException e) {
      halt(98);
    }
  }

  static String esc(String s) {
    StringBuilder b = null;
    for (int i = 0; i < s.length(); i++) {
      char c = s.charAt(i);
      if (c < ' ' || c == '\\' || c >= 0x7f) {
        if (b == null) b = new StringBuilder(s.length() + 32).append(s, 0, i);
        b.append(String.format("\\u%04x", (int) c));
      } else if (b != null) b.append(c);
    }
    return b == null ? s : b.toString();
  }

  static String unesc(String s) {
    StringBuilder b = new StringBuilder();
    for (int i = 0; i < s.length(); i++) {
      if (s.charAt(i) == '\\') {
        b.append((char) Integer.parseInt(s.substring(i + 2, i + 6), 16));
        i += 5;
      } else b.append(s.charAt(i));
    }
    return b.toString();
  }

  /** Records: 1 class, 2 message, 3.. frames; causes follow each other. RS = 0x1e between throwables, US = 0x1f inside. */
  static String chain(Throwable t) {
    StringBuilder b = new StringBuilder();
    Set<Throwable> seen = Collections.newSetFromMap(new IdentityHashMap<>());
    while (t != null && seen.add(t) && seen.size() < 12) {
      if (b.length() > 0) b.append('\u001e');
      String m;
      try {
        m = String.valueOf(t.getMessage());
      } catch (Throwable x) {
        m = "<getMessage threw " + x + ">";
      }
      b.append(t.getClass().getName()).append('\u001f').append(m.length() > 8000 ? m.substring(0, 8000) : m);
      try {
        b.append('\u001f');
        frames(b, t.getStackTrace(), 40);
        t = t.getCause();
      } catch (Throwable x) {
        break;
      }
    }
    return b.toString();
  }

  /** The harness's own frames; in platform mode JUnit itself may be under test. */
  static String[] noise = {"java.lang.reflect.", "jdk.internal.reflect.", "Oss"};

  static void frames(StringBuilder b, StackTraceElement[] st, int max) {
    int n = 0;
    each:
    for (int i = 0; i < st.length && n < max; i++) {
      for (String p : noise) if (st[i].getClassName().startsWith(p)) continue each;
      if (n++ > 0) b.append('\u001f');
      b.append(st[i].getClassName()).append('.').append(st[i].getMethodName()).append(':').append(st[i].getLineNumber());
    }
  }

  static final java.util.regex.Pattern HASH = java.util.regex.Pattern.compile("(@|0x)[0-9a-f]{3,16}\\b");
  static final java.util.regex.Pattern LAMBDA = java.util.regex.Pattern.compile("\\$\\$Lambda[/$\\d]*");

  /** Makes a display name stable between two JVMs. */
  static String norm(String s) {
    if (s.indexOf('@') >= 0 || s.indexOf('x') >= 0) s = HASH.matcher(s).replaceAll("$1H");
    if (s.contains("$$Lambda")) s = LAMBDA.matcher(s).replaceAll("\\$\\$Lambda");
    return s;
  }

  /** Drops output after 20 MB: a miscompiled loop must not fill the disk. */
  static final class Capped extends FilterOutputStream {
    long left = 20_000_000;

    Capped(OutputStream o) {
      super(o);
    }

    @Override public synchronized void write(int b) throws IOException {
      if (--left > 0) out.write(b);
    }

    @Override public synchronized void write(byte[] b, int o, int n) throws IOException {
      if ((left -= n) > 0) out.write(b, o, n);
    }
  }

  // ---- discovery: the rule surefire's JUnit 4 provider uses

  static void discover(String mode, Path in, Path to) throws IOException {
    List<String> keep = new ArrayList<>();
    for (String n : Files.readAllLines(in)) {
      try {
        Class<?> c = Class.forName(n, false, OssTestRunner.class.getClassLoader());
        if (mode.equals("junit4") ? isJUnit4(c) : !Modifier.isAbstract(c.getModifiers())) keep.add(n);
      } catch (Throwable t) {
        System.err.println("cannot load " + n + ": " + t);
      }
    }
    Files.write(to, keep);
  }

  static boolean isJUnit4(Class<?> c) throws Exception {
    if (Modifier.isAbstract(c.getModifiers()) || c.isInterface() || c.isAnonymousClass() || c.isLocalClass()) return false;
    for (Class<?> k = c; k != null && k != Object.class; k = k.getSuperclass()) {
      if (k.getName().equals("junit.framework.TestCase")) return true;
      for (var an : k.getDeclaredAnnotations()) if (an.annotationType().getName().equals("org.junit.runner.RunWith")) return true;
      for (Method m : k.getDeclaredMethods()) {
        if (k == c && Modifier.isPublic(c.getModifiers()) && m.getName().equals("suite") && m.getParameterCount() == 0
            && Modifier.isStatic(m.getModifiers()) && Modifier.isPublic(m.getModifiers())) return true;
        for (var an : m.getDeclaredAnnotations()) if (an.annotationType().getName().equals("org.junit.Test")) return true;
      }
    }
    return false;
  }
}
