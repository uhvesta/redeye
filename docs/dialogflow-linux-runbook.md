# Dialogflow v2 Proto — Linux x86-64 Verification & Benchmark Runbook

Exact, reproducible steps to finish generating the `ref17` reference for
`java-dialogflow/proto-google-cloud-dialogflow-v2`, verify byte-for-byte parity
with `javac 24 --release 17`, measure cold and warm CPU for both `redeye` and
`javac 24`, and compare against the `REMAINING.md` §4 speed target.

> **Status:** Authoring / runbook only. No compilation, `blood`, `javac`, or
> `redeye` benchmark commands were run when producing this document.

---

## 1. Environment Variables (Use Everywhere Below)

```bash
export REDEYE_WORK="${REDEYE_WORK:-$HOME/redeye-work}"
export DF_DIR="${DF_DIR:-$REDEYE_WORK/gcj-recovery}"
export GCJ_DIR="$DF_DIR"
export JAVA_HOME="$HOME/.local-jdks/jdk-24"
export REDEYE_EXE="${REDEYE_EXE:-$PWD/build/redeye}"
```

Verify paths and tool versions before running anything:

```bash
test -d "$DF_DIR/google-cloud-java" && test -f "$DF_DIR/plan.json" && test -f "$DF_DIR/mods.txt"
test -x "$JAVA_HOME/bin/javac"
grep '^JAVA_VERSION=' "$JAVA_HOME/release"
test -x "$REDEYE_EXE"
```

---

## 2. Current State of `$DF_DIR` (`gcj-recovery`)

Inspected read-only on Linux x86-64.

### Present

| Path | Size / Count | Notes |
|---|---|---|
| `google-cloud-java/` | ~465 MiB | Git HEAD `23bbcc380db` |
| `jars/` | 29 `.jar` files (~35 MiB) | All 10 external classpath JARs and both annotation-processor (`pp`) JARs exist: `auto-value-1.11.0.jar`, `auto-service-annotations-1.1.1.jar` |
| `mods.txt` | 129 B, 3 lines | Dependency order: `sdk-platform-java/api-common-java`, `java-common-protos/proto-google-common-protos`, `java-dialogflow/proto-google-cloud-dialogflow-v2` |
| `plan.json` | 13,798 B, 7 modules | 3 modules in `mods.txt` plus 4 `google-auth-library-java/*` modules; all `"rel": 8`, `"miss": []` |
| `prof/df.cp` | 1,411 B, 12 entries | **No trailing newline.** Well under Linux `MAX_ARG_STRLEN` (131,072 B). 10 external JARs exist; **2 entries are missing** because they point under `modjars/` (see below) |
| `prof/df.files` | 136,614 B, 732 lines | **No trailing newline.** All 732 `.java` paths exist |

Source inventory for the 3 modules in `mods.txt`:

| Module | `.java` files | Bytes | `module-info.java` | `auto.value` / `auto.service` / `openjdk.jmh` hits |
|---|---:|---:|---:|---:|
| `sdk-platform-java/api-common-java` | 25 | 0.14 MB | 0 | 1 (`PathTemplate.java`: `import com.google.auto.value.AutoValue;`) |
| `java-common-protos/proto-google-common-protos` | 394 | 10.63 MB | 0 | 0 |
| `java-dialogflow/proto-google-cloud-dialogflow-v2` | 732 | 24.49 MB | 0 | 0 |

### Missing (Must Be Generated)

| Path | Why Needed | How Created |
|---|---|---|
| `ref17/` | Cached `javac --release 17` reference JARs, `.json` metadata, and `.files` lists for all 3 modules | Step 3 (`run2.py ref`) |
| `gen17/` | Generated sources for `sdk-platform-java/api-common-java` (triggered by `PathTemplate.java` importing `AutoValue`) | Automatically created by `run2.py ref` via `javac -proc:only` using `plan.json` `pp` JARs |
| `modjars/` | `prof/df.cp` references `modjars/java-common-protos__proto-google-common-protos.jar` and `modjars/sdk-platform-java__api-common-java.jar` (not `ref17/`) | Step 3 (relative symlinks to `../ref17/*.jar`) |
| `out/`, `logs/`, `diffs/`, `prof/dfver/` | Scratch/report outputs | Created during verification and benchmark runs |

### Host Toolchain Notes (Linux x86-64)

- `$HOME/.local-jdks/jdk-24` is Temurin `24.0.2+12`.
- `/usr/lib/jvm/` also provides OpenJDK 17, 21, and 25 (for future JDK-matched checks per `REMAINING.md` §4).
- `perf` is **not** installed and `/proc/sys/kernel/perf_event_paranoid` is `2`, so hardware instruction counts (`G`) are unavailable unless `perf` is installed and permitted.
- `/usr/bin/time` (GNU time) is **not** installed, so `tools/corpus/pq.sh` automatically selects `PQ_TIMER=py` (`os.wait4()` `rusage`), and `tools/corpus/gcj/prof.sh` falls back to its plain branch.

### Known Script Gotchas on `stage/wave2-ultra` (`f0fae6c`)

1. **`pq.sh` ignores `GCJ_DIR` on `f0fae6c`.** It hardcodes `GCJ_REF="$WORK/gcj/ref17"` and `DF_CP="$WORK/gcj/prof/df.cp"`. Either use a branch/cherry-pick containing `GCJ_DIR` support (`fix/3e-dialogflow-linux-prep` `dbb5851` or `fix/3e-gcj-modjars-fix` `a64f1d2`), or temporarily symlink `$REDEYE_WORK/gcj -> "$DF_DIR"` when invoking unmodified `pq.sh`.
2. **`modjars/` vs `ref17/`.** `run2.py ref` writes dependency JARs to `$DF_DIR/ref17/<mod>.jar`, whereas `prof/df.cp` expects `$DF_DIR/modjars/<mod>.jar`. Symlinking the 2 JARs (Step 3) keeps `df.cp`, `dfcmp.sh`, and `pq.sh` consistent without editing `df.cp`.
3. **No trailing newline in `prof/df.cp`.** Bash `while read -r p` drops the 12th entry (`j2objc-annotations-3.1.jar`); always parse `df.cp` with Python or `while IFS= read -r p || [ -n "$p" ]`.
4. **Baked-in absolute paths.** `plan.json`, `prof/df.cp`, and `prof/df.files` contain absolute paths matching the machine where `gcj-recovery` was prepared. If `$DF_DIR` moves to another location or user home, regenerate them before running Step 3.
5. **External `gp-f` single-argv classpath limit.** Not hit by Dialogflow (`df.cp` is 1,411 B), and guarded on Linux in `fix/3e-dialogflow-linux-prep` (`dbb5851`).
6. **`tools/ParityServer.java` cannot run Dialogflow directly.** It accepts raw source file paths without `-cp` or `@argfile`. Use the self-contained `WarmJavac.java` harness in Step 4.4 instead.
7. **`tools/harness/incbench.py` expects `$REDEYE_WORK/corpus/out/<name>`.** It does not read `$DF_DIR/ref17/` directly, so Step 4.2 uses a minimal inline worker client reusing `tools/test_bazel_worker.py`'s wire codec.

---

## 3. Generate `ref17` with JDK 24 (`--release 17`)

Run from the `redeye` repository root.

```bash
export REDEYE_WORK="${REDEYE_WORK:-$HOME/redeye-work}"
export DF_DIR="${DF_DIR:-$REDEYE_WORK/gcj-recovery}"
export GCJ_DIR="$DF_DIR"
export JAVA_HOME="$HOME/.local-jdks/jdk-24"

# Build ref17 JARs, metadata JSON, and .files lists for all 3 modules in dependency order.
# This also runs javac -proc:only for api-common-java (AutoValue) into $DF_DIR/gen17/.
LIMIT=10000000 python3 -I tools/corpus/gcj/run2.py ref "$DF_DIR/mods.txt" 17
```

Populate `$DF_DIR/modjars/` so `$DF_DIR/prof/df.cp` resolves cleanly:

```bash
mkdir -p "$DF_DIR/modjars"
ln -sfn "../ref17/sdk-platform-java__api-common-java.jar" \
  "$DF_DIR/modjars/sdk-platform-java__api-common-java.jar"
ln -sfn "../ref17/java-common-protos__proto-google-common-protos.jar" \
  "$DF_DIR/modjars/java-common-protos__proto-google-common-protos.jar"
```

Verify `ref17`, `gen17`, and all 12 `prof/df.cp` entries (newline-safe Python check):

```bash
python3 -I - "$DF_DIR" <<'PY'
import json, os, pathlib, sys
df = pathlib.Path(sys.argv[1])
mods = [l.strip() for l in (df / "mods.txt").read_text().splitlines() if l.strip()]
for m in mods:
    n = m.replace("/", "__")
    meta = df / "ref17" / f"{n}.json"
    d = json.loads(meta.read_text())
    print(f"{n}: ok={d.get('ok')} files={d.get('files')} classes={d.get('classes')} javac={d.get('javac')}")
    assert d.get("ok") is True, f"ref17 failed for {m}: {d}"
    assert (df / "ref17" / f"{n}.jar").is_file()
    assert (df / "ref17" / f"{n}.files").is_file()
cp = (df / "prof" / "df.cp").read_text().strip().split(":")
missing = [p for p in cp if not os.path.isfile(p)]
print(f"df.cp entries={len(cp)} missing={len(missing)}")
assert len(cp) == 12 and not missing, f"missing cp entries: {missing}"
PY
```

> **Note for JDK 17-native checks (`REMAINING.md` §4):** Do **not** overwrite
> JDK 24's `ref17/`. To compare against JDK 17's own `javac`, move or copy
> `ref17/` (or use a separate `GCJ_DIR`) and rerun with
> `JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64`.

---

## 4. CPU Measurements (`redeye` and `javac 24`, Cold & Warm)

All commands assume the exports from Step 1 and that Step 3 succeeded.
Run on a quiet machine (no concurrent `blood build`, `javac`, or test suites).
Set `DF_N="java-dialogflow__proto-google-cloud-dialogflow-v2"` for brevity:

```bash
export DF_N="java-dialogflow__proto-google-cloud-dialogflow-v2"
export DF_CP="$DF_DIR/prof/df.cp"
export DF_FILES="$DF_DIR/ref17/$DF_N.files"
export DF_JAR="$DF_DIR/ref17/$DF_N.jar"
export DF_CP_ARG="$DF_DIR/prof/df.cp.arg"

python3 -I - "$DF_CP_ARG" "$DF_CP" <<'PY'
import pathlib, sys
arg, cp_file = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
cp = cp_file.read_text(encoding="utf-8").strip().replace("\n", "")
if any(ch in cp for ch in (" ", "\t", '"', "'", "\\")):
    cp = '"' + cp.replace("\\", "\\\\").replace('"', '\\"') + '"'
arg.parent.mkdir(parents=True, exist_ok=True)
arg.write_text(f"-cp\n{cp}\n", encoding="utf-8")
PY
```

### 4.1 `redeye` Cold CLI CPU (1 Discard + 3 Measured Runs)

Option A — via `tools/corpus/pq.sh` (also checks byte equality against `$DF_JAR`;
see Gotcha 1 in §2 if running on unmodified `f0fae6c`):

```bash
# On f0fae6c (before dbb5851/a64f1d2), create a temporary symlink if $REDEYE_WORK/gcj does not exist:
#   test -e "$REDEYE_WORK/gcj" || ln -s "$DF_DIR" "$REDEYE_WORK/gcj"
PQ_REPOS="" REDEYE_WORK="$REDEYE_WORK" GCJ_DIR="$DF_DIR" JAVA_HOME="$JAVA_HOME" \
  bash tools/corpus/pq.sh "$REDEYE_EXE"
```

Option B — direct `os.wait4()` cold measurement (no `pq.sh` symlink needed, no
external `perf`/`/usr/bin/time` required):

```bash
python3 -I - "$REDEYE_EXE" "$DF_DIR" "$DF_CP_ARG" "$DF_FILES" <<'PY'
import os, re, shutil, statistics, subprocess, sys, time
exe, df_dir, cp_arg, files = sys.argv[1:5]
exe = os.path.abspath(exe)
out_dir = os.path.join(df_dir, "prof", "bench_rd_cold")
env = dict(os.environ, REDEYE_TRACE="1")
cpus, walls, rsss, tiers = [], [], [], []
for i in range(4):  # run 0 discarded (OS page cache warm-up)
    shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.monotonic()
    p = subprocess.Popen(
        [exe, "--verbose", "-nowarn", "-proc:none", "--release", "17",
         f"@{cp_arg}", "-d", out_dir, f"@{files}"],
        cwd=df_dir, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    out_b = p.stdout.read()
    _pid, status, ru = os.wait4(p.pid, 0)
    rc = os.waitstatus_to_exitcode(status)
    wall = time.monotonic() - t0
    cpu = ru.ru_utime + ru.ru_stime
    rss_mb = ru.ru_maxrss / 1024.0
    txt = out_b.decode("utf-8", "replace")
    found = [m.group(1) for m in re.finditer(r"tier=([A-Z][^\r\n]*)", txt) if "reason" not in m.group(1)]
    tier = found[-1] if found else f"rc={rc}"
    tag = "discard" if i == 0 else f"run {i}"
    print(f"redeye cold {tag:7}: rc={rc} cpu={cpu:.2f}s wall={wall:.2f}s rss={rss_mb:.1f}MB tier={tier}")
    if rc != 0:
        sys.exit(f"redeye failed (rc={rc}):\n{txt[-2000:]}")
    if i > 0:
        cpus.append(cpu); walls.append(wall); rsss.append(rss_mb); tiers.append(tier)
shutil.rmtree(out_dir, ignore_errors=True)
print(f"MEDIAN redeye cold: cpu={statistics.median(cpus):.2f}s wall={statistics.median(walls):.2f}s rss={statistics.median(rsss):.1f}MB tier={tiers[-1]}")
PY
```

Optional profiling (uses `perf record -g` when available, otherwise GNU `time`,
otherwise plain stderr summary):

```bash
GCJ_DIR="$DF_DIR" JAVA_HOME="$JAVA_HOME" \
  bash tools/corpus/gcj/prof.sh "$REDEYE_EXE" df "$DF_CP" "$DF_FILES"
```

### 4.2 `redeye` Warm Persistent-Worker CPU (`--persistent_worker`)

Measures three distinct steady-state modes inside a single `--persistent_worker`
process using `tools/test_bazel_worker.py`'s wire codec and `/proc/<pid>/stat`
(`utime + stime`):

1. `worker first` — first compile inside a freshly started worker process.
2. `worker rebuild` — repeat compile with `inputs=[]` (empty digests) to avoid
   a no-op cache hit and measure full warm-process compile cost.
3. `worker unchanged` — repeat compile with SHA-256 input digests (measures
   incremental cache-hit overhead).

```bash
python3 -I - "$PWD" "$REDEYE_EXE" "$DF_DIR" "$DF_CP" "$DF_FILES" <<'PY'
import hashlib, importlib.util, os, pathlib, statistics, subprocess, sys, time
repo, exe, df_dir, cp_file, files_path = sys.argv[1:6]
spec = importlib.util.spec_from_file_location("test_bazel_worker", os.path.join(repo, "tools", "test_bazel_worker.py"))
w = importlib.util.module_from_spec(spec)
sys.modules["test_bazel_worker"] = w
spec.loader.exec_module(w)

cp = pathlib.Path(cp_file).read_text(encoding="utf-8").strip().replace("\n", "")
srcs = [l.strip() for l in pathlib.Path(files_path).read_text(encoding="utf-8").splitlines() if l.strip()]
cp_entries = [x for x in cp.split(":") if x]
out_jar = os.path.join(df_dir, "prof", "bench_rd_warm.jar")
stderr_log = os.path.join(df_dir, "prof", "bench_rd_warm.stderr")

def proc_cpu(pid):
    raw = pathlib.Path(f"/proc/{pid}/stat").read_text(encoding="utf-8")
    f = raw[raw.rfind(")") + 2:].split()
    return (int(f[11]) + int(f[12])) / float(os.sysconf("SC_CLK_TCK"))

def proc_rss_mb(pid):
    for line in pathlib.Path(f"/proc/{pid}/status").read_text(encoding="utf-8").splitlines():
        if line.startswith("VmRSS:"):
            return int(line.split()[1]) / 1024.0
    return 0.0

inputs = [w.WorkerInput(p, hashlib.sha256(open(p, "rb").read()).digest()) for p in srcs]
inputs += [w.WorkerInput(p, hashlib.sha256(open(p, "rb").read()).digest()) for p in cp_entries]

args = ["--release", "17", "-proc:none", "-nowarn", "-cp", cp,
        "--output", out_jar, "--verbose", "--target_label=//df:proto-dialogflow-v2", *srcs]

def run_req(p, use_digests):
    req = w.WorkRequest(arguments=args, inputs=inputs if use_digests else [])
    c0, t0 = proc_cpu(p.pid), time.monotonic()
    p.stdin.write(w.write_delimited(w.encode_work_request(req)))
    p.stdin.flush()
    resp = w.decode_work_response(w.read_delimited_stream(p.stdout))
    dt, dc = time.monotonic() - t0, proc_cpu(p.pid) - c0
    if resp.exit_code != 0:
        sys.exit(f"worker exit_code={resp.exit_code}: {resp.output[:2000]}")
    return dc, dt, resp.output.strip().splitlines()[0] if resp.output.strip() else ""

with open(stderr_log, "w", encoding="utf-8") as err_fh:
    p = subprocess.Popen(
        [os.path.abspath(exe), "--persistent_worker"],
        cwd=df_dir, env=dict(os.environ, JAVA_HOME=os.environ["JAVA_HOME"], REDEYE_TRACE="1"),
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err_fh,
    )
    try:
        c, t, note = run_req(p, True)
        print(f"worker first     : cpu={c:.2f}s wall={t:.2f}s rss={proc_rss_mb(p.pid):.1f}MB {note}")
        rebuilds = [run_req(p, False) for _ in range(3)]
        for i, (c, t, note) in enumerate(rebuilds, 1):
            print(f"worker rebuild {i} : cpu={c:.2f}s wall={t:.2f}s rss={proc_rss_mb(p.pid):.1f}MB {note}")
        # Prime digest cache, then measure 3 unchanged hits.
        run_req(p, True)
        hits = [run_req(p, True) for _ in range(3)]
        for i, (c, t, note) in enumerate(hits, 1):
            print(f"worker hit {i}     : cpu={c:.2f}s wall={t:.2f}s rss={proc_rss_mb(p.pid):.1f}MB {note}")
        print(f"MEDIAN worker rebuild  : cpu={statistics.median(x[0] for x in rebuilds):.2f}s wall={statistics.median(x[1] for x in rebuilds):.2f}s")
        print(f"MEDIAN worker unchanged: cpu={statistics.median(x[0] for x in hits):.2f}s wall={statistics.median(x[1] for x in hits):.2f}s")
    finally:
        p.stdin.close()
        p.wait()
        if os.path.exists(out_jar):
            os.remove(out_jar)
PY
```

### 4.3 `javac 24` Cold CPU Baseline (1 Discard + 3 Measured Runs)

Note: `$DF_DIR/ref17/$DF_N.json` already records the single cold `javac` CPU
time from Step 3 under `"javac"`. Use this loop for a repeatable median:

```bash
python3 -I - "$JAVA_HOME" "$DF_DIR" "$DF_CP_ARG" "$DF_FILES" <<'PY'
import os, shutil, statistics, subprocess, sys, time
jh, df_dir, cp_arg, files = sys.argv[1:5]
javac = os.path.join(jh, "bin", "javac")
out_dir = os.path.join(df_dir, "prof", "bench_javac_cold")
cpus, walls, rsss = [], [], []
for i in range(4):  # run 0 discarded
    shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.monotonic()
    p = subprocess.Popen(
        [javac, "-nowarn", "-proc:none", "--release", "17",
         f"@{cp_arg}", "-d", out_dir, f"@{files}"],
        cwd=df_dir, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    out_b = p.stdout.read()
    _pid, status, ru = os.wait4(p.pid, 0)
    rc = os.waitstatus_to_exitcode(status)
    wall = time.monotonic() - t0
    cpu = ru.ru_utime + ru.ru_stime
    rss_mb = ru.ru_maxrss / 1024.0
    tag = "discard" if i == 0 else f"run {i}"
    print(f"javac24 cold {tag:7}: rc={rc} cpu={cpu:.2f}s wall={wall:.2f}s rss={rss_mb:.1f}MB")
    if rc != 0:
        sys.exit(out_b.decode("utf-8", "replace")[-2000:])
    if i > 0:
        cpus.append(cpu); walls.append(wall); rsss.append(rss_mb)
shutil.rmtree(out_dir, ignore_errors=True)
print(f"MEDIAN javac24 cold: cpu={statistics.median(cpus):.2f}s wall={statistics.median(walls):.2f}s rss={statistics.median(rsss):.1f}MB")
PY
```

### 4.4 `javac 24` Warm CPU Baseline (Single Persistent JVM)

Uses only standard public `javax.tools.ToolProvider` and
`com.sun.management.OperatingSystemMXBean` APIs (no `ParityServer`, which lacks
`-cp` support). Runs 2 warm-up compilations to let the JIT settle, then 3
measured compilations, reporting total process CPU seconds (matching `os.wait4()`
semantics, including GC/JIT threads) and wall seconds per round:

```bash
mkdir -p "$DF_DIR/prof/warm_javac_cls"
cat > "$DF_DIR/prof/WarmJavac.java" <<'JAVA'
import com.sun.management.OperatingSystemMXBean;
import java.io.IOException;
import java.io.StringWriter;
import java.lang.management.ManagementFactory;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import javax.tools.*;

public final class WarmJavac {
    static void rmtree(Path dir) throws IOException {
        if (!Files.exists(dir)) return;
        try (var w = Files.walk(dir)) {
            for (Path p : (Iterable<Path>) w.sorted(Comparator.reverseOrder())::iterator) {
                Files.delete(p);
            }
        }
    }

    public static void main(String[] args) throws Exception {
        Path cpFile = Path.of(args[0]);
        Path filesList = Path.of(args[1]);
        Path outDir = Path.of(args[2]);
        int warmup = args.length > 3 ? Integer.parseInt(args[3]) : 2;
        int rounds = args.length > 4 ? Integer.parseInt(args[4]) : 3;

        String cp = Files.readString(cpFile, StandardCharsets.UTF_8).trim().replace("\n", "");
        List<String> files = Files.readAllLines(filesList, StandardCharsets.UTF_8).stream()
            .map(String::trim).filter(s -> !s.isEmpty()).toList();
        var javac = ToolProvider.getSystemJavaCompiler();
        var osBean = (OperatingSystemMXBean) ManagementFactory.getOperatingSystemMXBean();
        List<Double> cpus = new ArrayList<>();
        List<Double> walls = new ArrayList<>();

        for (int i = 0; i < warmup + rounds; i++) {
            rmtree(outDir);
            Files.createDirectories(outDir);
            var diag = new StringWriter();
            long c0 = osBean.getProcessCpuTime();
            long t0 = System.nanoTime();
            boolean ok;
            try (var fm = javac.getStandardFileManager(null, Locale.ROOT, StandardCharsets.UTF_8)) {
                var opts = List.of("-nowarn", "-proc:none", "--release", "17", "-cp", cp, "-d", outDir.toString());
                ok = Boolean.TRUE.equals(javac.getTask(diag, fm, null, opts, null, fm.getJavaFileObjectsFromStrings(files)).call());
            }
            double wall = (System.nanoTime() - t0) / 1e9;
            double cpu = (osBean.getProcessCpuTime() - c0) / 1e9;
            if (!ok) {
                throw new RuntimeException("javac failed:\n" + diag);
            }
            boolean isWarm = i >= warmup;
            System.out.printf("javac24 warm %s %d: cpu=%.2fs wall=%.2fs%n",
                isWarm ? "run   " : "warmup", isWarm ? (i - warmup + 1) : (i + 1), cpu, wall);
            if (isWarm) {
                cpus.add(cpu);
                walls.add(wall);
            }
        }
        rmtree(outDir);
        Collections.sort(cpus);
        Collections.sort(walls);
        double medCpu = cpus.get(cpus.size() / 2);
        double medWall = walls.get(walls.size() / 2);
        System.out.printf("MEDIAN javac24 warm: cpu=%.2fs wall=%.2fs%n", medCpu, medWall);
    }
}
JAVA

"$JAVA_HOME/bin/javac" --release 17 -d "$DF_DIR/prof/warm_javac_cls" "$DF_DIR/prof/WarmJavac.java"
"$JAVA_HOME/bin/java" -cp "$DF_DIR/prof/warm_javac_cls" WarmJavac \
  "$DF_CP" "$DF_FILES" "$DF_DIR/prof/bench_javac_warm" 2 3
```

---

## 5. Verify Byte Equality

Run `tools/corpus/gcj/dfcmp.sh`:

```bash
GCJ_DIR="$DF_DIR" JAVA_HOME="$JAVA_HOME" \
  bash tools/corpus/gcj/dfcmp.sh "$REDEYE_EXE"
```

Pass criteria (from `REMAINING.md` §4):

1. Tier line prints `[redeye] tier=Hottest` with **no** `-> Normal` fallback lines.
   (Per `REMAINING.md` §4, any file compiled by `javac` is not evidence about `redeye`.)
2. Comparison line reports `javac N redeye N identical N differ [] extra []`
   (historical macOS arm64 reference count: 2,320 classes across 732 files;
   confirm the exact count against the Linux `ref17` JAR).
3. If any class differs, inspect the first bytecode differences without constant-pool
   numbers using:

```bash
python3 -I tools/corpus/gcj/jd.py "<ref.class>" "<redeye.class>" 400
```

Optional full harness JSONL check (also exercises `run2.py` + `sum.py`):

```bash
GCJ_DIR="$DF_DIR" JAVA_HOME="$JAVA_HOME" LIMIT=10000000 \
  python3 -I tools/corpus/gcj/run2.py rd "$REDEYE_EXE" "$DF_DIR/prof/df-rd-17.jsonl" "$DF_DIR/mods.txt" 17
python3 -I tools/corpus/gcj/sum.py "$DF_DIR/prof/df-rd-17.jsonl" 17
```

---

## 6. Compare Against `REMAINING.md` §4 Speed Target

`REMAINING.md` §4 proposed speed target:

- **Target:** `redeye_cpu_s / javac_warm_cpu_s <= 1/3` (`<= 0.333`) on Dialogflow,
  with **0 differing classes**, **0 extra classes**, and **`tier=Hottest`**.
- Also record `redeye_cpu_s / javac_cold_cpu_s`, peak RSS (MB), and — whenever
  `perf` is available — hardware instruction count (`G`), since `REMAINING.md` §5
  recommends gating optimizations on instructions rather than wall/CPU seconds
  on busy machines.

Historical reference from `REMAINING.md` §2 (**macOS arm64 only — NOT a Linux baseline**):

| Metric | Historical macOS arm64 (`REMAINING.md` §2) |
|---|---:|
| Files / identical classes | 732 files / 2,320 classes |
| `javac 24` cold CPU | 27.4 s |
| `javac 24` warm CPU | 9.9 s |
| `redeye` CPU (earlier / latest build) | 8.6 s / 9.4 s |
| `redeye` vs warm `javac` ratio | 0.87x / 0.95x |
| Target (`<= 1/3` warm `javac` = 3.30 s) | **not yet met** (~2.6x–2.8x reduction remaining) |

Linux x86-64 results table (fill in after executing Steps 3–5):

| Measurement | CPU (s) | Wall (s) | Peak RSS (MB) | Instr (G) | Tier / Parity | Ratio vs Warm `javac` |
|---|---:|---:|---:|---:|---|---:|
| `javac 24` cold (`--release 17`) | TBD | TBD | TBD | n/a | ref | — |
| `javac 24` warm (single JVM) | TBD | TBD | TBD | n/a | ref | 1.00x |
| `redeye` cold CLI | TBD | TBD | TBD | n/a | TBD | TBD |
| `redeye` warm worker (`rebuild`, empty digests) | TBD | TBD | TBD | n/a | TBD | TBD |
| `redeye` warm worker (`unchanged`, SHA-256) | TBD | TBD | TBD | n/a | TBD | TBD |

Decision helper (plug in the measured median CPU seconds):

```bash
python3 -I - <<'PY'
redeye_cpu = 0.0      # replace with median redeye cold CLI (or worker rebuild) CPU s
javac_warm_cpu = 0.0  # replace with median javac 24 warm CPU s
javac_cold_cpu = 0.0  # replace with median javac 24 cold CPU s
if javac_warm_cpu <= 0 or redeye_cpu <= 0:
    raise SystemExit("fill in measured CPU seconds first")
ratio_warm = redeye_cpu / javac_warm_cpu
ratio_cold = redeye_cpu / javac_cold_cpu if javac_cold_cpu > 0 else float("nan")
print(f"vs warm javac: {ratio_warm:.3f}x  (target <= 0.333x: {'PASS' if ratio_warm <= 1/3 else 'FAIL'})")
print(f"vs cold javac: {ratio_cold:.3f}x")
print(f"budget for 1/3 warm javac: {javac_warm_cpu / 3:.2f}s (need {redeye_cpu / (javac_warm_cpu / 3):.2f}x speedup)")
PY
```
