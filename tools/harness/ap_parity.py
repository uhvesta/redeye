#!/usr/bin/env python3
"""Compare redeye vs javac with REAL annotation processors enabled (REMAINING.md §3F.3).

Supports built-in self-contained fixtures for real annotation processors (AutoValue, Immutables,
Vavr Match, Spring Boot Configuration Processor, JMH, and Dagger) as well as custom source trees
for testing real open-source repositories.

Offline by default: resolves JARs from local caches, respecting ~/.m2/settings.xml
(<localRepository> and <mirror>), $MAVEN_USER_HOME, $REDEYE_M2_REPO, $GRADLE_USER_HOME, and
$MAVEN_BASE. Pass --fetch-missing to download missing JARs from the configured mirror
(default: https://maven-central.storage-download.googleapis.com/maven2/).

Examples:
    tools/harness/ap_parity.py --list
    tools/harness/ap_parity.py --only autovalue immutables --mode both --verify
    tools/harness/ap_parity.py --control --only autovalue
    tools/harness/ap_parity.py --sources path/to/src --cp a.jar:b.jar \\
        --processorpath proc.jar --processor com.example.MyProcessor --release 17

Exit code: 0 all runnable cases match natively (or skipped due to missing optional JARs),
           1 any diff/fallback/error (or missing JAR when --strict-missing is set),
           2 bad CLI setup.
"""
from __future__ import annotations

import argparse
import dataclasses
import glob
import hashlib
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Optional

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
HOME = Path.home()
DEFAULT_MAVEN_BASE = "https://maven-central.storage-download.googleapis.com/maven2/"
GRADLE_ROOT = Path(os.environ.get("GRADLE_USER_HOME", str(HOME / ".gradle"))) / "caches/modules-2/files-2.1"
NATIVE_AP_TIERS = ("Hotish", "Hot", "Hottest")


def _expand_m2_expr(val: str) -> str:
    val = val.replace("${user.home}", str(HOME))
    val = re.sub(r"\$\{env\.([^}]+)\}", lambda m: os.environ.get(m.group(1), ""), val)
    return os.path.expanduser(val.strip())


def parse_m2_settings(settings_path: Optional[Path] = None) -> tuple[Optional[Path], Optional[str]]:
    """Read <localRepository> and central/<mirror> URL from Maven settings.xml."""
    if settings_path is None:
        m2_home = Path(os.environ.get("MAVEN_USER_HOME", str(HOME / ".m2")))
        settings_path = m2_home / "settings.xml"
    if not settings_path.is_file():
        return None, None
    try:
        root = ET.parse(settings_path).getroot()
    except (OSError, ET.ParseError):
        return None, None
    ns = root.tag.split("}", 1)[0] + "}" if root.tag.startswith("{") else ""
    lr_text = root.findtext(f"{ns}localRepository")
    local_repo = Path(_expand_m2_expr(lr_text)) if lr_text and lr_text.strip() else None
    mirror_url: Optional[str] = None
    fallback_url: Optional[str] = None
    for m in root.findall(f"{ns}mirrors/{ns}mirror"):
        url = (m.findtext(f"{ns}url") or "").strip()
        mirror_of = (m.findtext(f"{ns}mirrorOf") or "").strip()
        if not url:
            continue
        tokens = {t.strip() for t in mirror_of.split(",")}
        if "central" in tokens or "*" in tokens:
            mirror_url = url
            break
        if "external:*" in tokens and fallback_url is None:
            fallback_url = url
    return local_repo, mirror_url or fallback_url


def jar_roots(settings_path: Optional[Path] = None) -> list[Path]:
    roots: list[Path] = []
    if os.environ.get("REDEYE_M2_REPO"):
        roots.append(Path(os.environ["REDEYE_M2_REPO"]).expanduser())
    local_repo, _ = parse_m2_settings(settings_path)
    if local_repo is not None:
        roots.append(local_repo)
    roots.append(Path(os.environ.get("MAVEN_USER_HOME", str(HOME / ".m2"))) / "repository")
    roots.append(HOME / ".cache/langserve-tools/m2")
    out: list[Path] = []
    seen: set[Path] = set()
    for r in roots:
        if r not in seen:
            seen.add(r)
            out.append(r)
    return out


def resolve_maven_mirror(settings_path: Optional[Path] = None, override: Optional[str] = None) -> str:
    if override:
        return override if override.endswith("/") else override + "/"
    env_base = os.environ.get("MAVEN_BASE")
    if env_base:
        return env_base if env_base.endswith("/") else env_base + "/"
    _, mirror = parse_m2_settings(settings_path)
    base = mirror or DEFAULT_MAVEN_BASE
    return base if base.endswith("/") else base + "/"


def _jdk_major(jdk: Path) -> Optional[int]:
    rel = jdk / "release"
    if not rel.is_file():
        return None
    m = re.search(r'^JAVA_VERSION="([^"]+)"', rel.read_text(errors="replace"), re.M)
    if not m:
        return None
    parts = re.findall(r"\d+", m.group(1))
    if not parts:
        return None
    return int(parts[1]) if parts[0] == "1" and len(parts) > 1 else int(parts[0])


def detect_jdk() -> Path:
    """Locate JDK 24 if installed (even if JAVA_HOME is another version), else JAVA_HOME or newest JDK."""
    env_jdk: Optional[Path] = None
    env = os.environ.get("JAVA_HOME")
    if env and (Path(env) / "bin/javac").is_file():
        env_jdk = Path(env)
        if _jdk_major(env_jdk) == 24:
            return env_jdk
    pats = [
        "~/.local-jdks/*/Contents/Home",
        "~/.local-jdks/*/*/Contents/Home",
        "~/.local-jdks/*/*",
        "~/.local-jdks/*",
        "/Library/Java/JavaVirtualMachines/*/Contents/Home",
        "/usr/lib/jvm/*",
    ]
    found: list[tuple[int, Path]] = []
    seen: set[Path] = set()
    for pat in pats:
        for h in sorted(glob.glob(os.path.expanduser(pat))):
            p = Path(h)
            try:
                rp = p.resolve()
            except OSError:
                continue
            if rp in seen or not (p / "bin/javac").is_file():
                continue
            ver = _jdk_major(p)
            if ver is None:
                continue
            seen.add(rp)
            if ver == 24:
                return p
            found.append((ver, p))
    if env_jdk is not None:
        return env_jdk
    if found:
        found.sort(key=lambda x: x[0], reverse=True)
        return found[0][1]
    javac = shutil.which("javac")
    if javac:
        return Path(javac).resolve().parent.parent
    return Path("javac-not-found")


def default_redeye_bin() -> Path:
    if os.environ.get("REDEYE_BIN"):
        return Path(os.environ["REDEYE_BIN"]).expanduser()
    return TOOLS.parent / "build/redeye"


def coord_rel_path(coord: str) -> str:
    group, art, ver = coord.split(":")
    return f"{group.replace('.', '/')}/{art}/{ver}/{art}-{ver}.jar"


def find_jar(
    coord: str,
    roots: list[Path],
    mirror_url: str,
    fetch: bool = False,
) -> Optional[Path]:
    group, art, ver = coord.split(":")
    rel = coord_rel_path(coord)
    for r in roots:
        cand = r / rel
        if cand.is_file():
            return cand
    for hit in glob.glob(str(GRADLE_ROOT / group / art / ver / "*" / f"{art}-{ver}.jar")):
        p = Path(hit)
        if p.is_file():
            return p
    if not fetch:
        return None
    dst = roots[0] / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + ".part")
    url = mirror_url + rel
    try:
        with urllib.request.urlopen(url, timeout=60) as resp:
            tmp.write_bytes(resp.read())
        tmp.replace(dst)
        return dst
    except (OSError, urllib.error.URLError) as e:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"failed to fetch {coord} from {url}: {e}") from e


def quote_arg(s: str) -> str:
    if not s:
        return '""'
    if s.startswith("@") or any(ch.isspace() or ch in ('"', "'", "\\", "#") for ch in s):
        escaped = (
            s.replace("\\", "\\\\")
            .replace('"', '\\"')
            .replace("\r", "\\r")
            .replace("\n", "\\n")
            .replace("\f", "\\f")
        )
        return f'"{escaped}"'
    return s


def kill_process_tree(p: subprocess.Popen) -> None:
    if os.name == "posix":
        try:
            os.killpg(os.getpgid(p.pid), signal.SIGKILL)
            return
        except (OSError, ProcessLookupError):
            pass
    try:
        p.kill()
    except OSError:
        pass


# ---------------------------------------------------------------------------------------------------------------------
# Built-in real annotation processor specs and synthetic fixtures


@dataclasses.dataclass(frozen=True)
class ApSpec:
    name: str
    description: str
    ap_coords: tuple[str, ...]
    cp_coords: tuple[str, ...]
    processors: tuple[str, ...]
    release: int
    sources: dict[str, str]
    main_class: str = ""
    alt_coords: dict[str, tuple[str, ...]] = dataclasses.field(default_factory=dict)
    notes: str = ""


SPECS: dict[str, ApSpec] = {
    "autovalue": ApSpec(
        name="autovalue",
        description="Google AutoValue (@AutoValue, @AutoValue.Builder, @AutoOneOf)",
        ap_coords=("com.google.auto.value:auto-value:1.10",),
        cp_coords=("com.google.auto.value:auto-value-annotations:1.11.1",),
        alt_coords={"com.google.auto.value:auto-value-annotations": ("1.11.0", "1.7.4")},
        processors=(
            "com.google.auto.value.processor.AutoValueProcessor",
            "com.google.auto.value.processor.AutoOneOfProcessor",
        ),
        release=17,
        main_class="demo.Main",
        notes="auto-value:1.10 is a shaded self-contained processor JAR.",
        sources={
            "demo/User.java": """\
package demo;

import com.google.auto.value.AutoValue;
import java.util.List;

@AutoValue
public abstract class User {
  public abstract String name();
  public abstract int age();
  public abstract List<String> roles();

  public static Builder builder() {
    return new AutoValue_User.Builder();
  }

  @AutoValue.Builder
  public abstract static class Builder {
    public abstract Builder setName(String name);
    public abstract Builder setAge(int age);
    public abstract Builder setRoles(List<String> roles);
    public abstract User build();
  }
}
""",
            "demo/Outcome.java": """\
package demo;

import com.google.auto.value.AutoOneOf;

@AutoOneOf(Outcome.Kind.class)
public abstract class Outcome {
  public enum Kind { OK, ERROR }

  public abstract Kind getKind();
  public abstract int ok();
  public abstract String error();

  public static Outcome ofOk(int value) {
    return AutoOneOf_Outcome.ok(value);
  }

  public static Outcome ofError(String message) {
    return AutoOneOf_Outcome.error(message);
  }
}
""",
            "demo/Main.java": """\
package demo;

import java.util.List;

public final class Main {
  public static void main(String[] args) {
    User u = User.builder().setName("ada").setAge(36).setRoles(List.of("eng", "lead")).build();
    Outcome o1 = Outcome.ofOk(42);
    Outcome o2 = Outcome.ofError("boom");
    System.out.println(u.name() + ":" + u.age() + ":" + u.roles());
    System.out.println(o1.getKind() + "=" + o1.ok() + "," + o2.getKind() + "=" + o2.error());
  }
}
""",
        },
    ),
    "immutables": ApSpec(
        name="immutables",
        description="Immutables (@Value.Immutable builder + derived value)",
        ap_coords=("org.immutables:value:2.12.1",),
        cp_coords=("org.immutables:value:2.12.1",),
        processors=("org.immutables.processor.ProxyProcessor",),
        release=17,
        main_class="demo.Main",
        notes="org.immutables:value:2.12.1 is shaded with zero transitive runtime deps.",
        sources={
            "demo/Point.java": """\
package demo;

import java.util.List;
import org.immutables.value.Value;

@Value.Immutable
public interface Point {
  int x();
  int y();
  List<String> tags();

  @Value.Derived
  default int manhattan() {
    return Math.abs(x()) + Math.abs(y());
  }
}
""",
            "demo/Main.java": """\
package demo;

public final class Main {
  public static void main(String[] args) {
    Point p = ImmutablePoint.builder().x(3).y(-4).addTags("a", "b").build();
    System.out.println(p.x() + "," + p.y() + ":" + p.manhattan() + ":" + p.tags());
  }
}
""",
        },
    ),
    "vavr-match": ApSpec(
        name="vavr-match",
        description="Vavr Match (@Patterns / @Unapply pattern codegen)",
        ap_coords=(
            "io.vavr:vavr-match-processor:1.0.0",
            "io.vavr:vavr-match:1.0.0",
        ),
        cp_coords=("io.vavr:vavr-match:1.0.0",),
        processors=("io.vavr.match.PatternsProcessor",),
        release=17,
        main_class="demo.Main",
        notes="Uses minimal local io.vavr.Tuple1 stub to avoid mixing vavr:0.10.2 with vavr-match:1.0.0.",
        sources={
            "io/vavr/Tuple1.java": """\
package io.vavr;

public final class Tuple1<T1> {
  public final T1 _1;

  public Tuple1(T1 t1) {
    this._1 = t1;
  }
}
""",
            "io/vavr/API.java": """\
package io.vavr;

import java.util.function.Function;

public final class API {
  public static final class Match {
    public interface Pattern<T, R> {}

    public static final class Pattern1<T, _1> {
      public final Class<T> type;
      public final Pattern<_1, ?> p1;
      public final Function<? super T, ? extends Tuple1<?>> unapply;

      private Pattern1(Class<T> type, Pattern<_1, ?> p1, Function<? super T, ? extends Tuple1<?>> unapply) {
        this.type = type;
        this.p1 = p1;
        this.unapply = unapply;
      }

      public static <T, _1> Pattern1<T, _1> of(Class<T> type, Pattern<_1, ?> p1, Function<? super T, ? extends Tuple1<?>> unapply) {
        return new Pattern1<>(type, p1, unapply);
      }
    }
  }
}
""",
            "demo/Box.java": """\
package demo;

import io.vavr.Tuple1;
import io.vavr.match.annotation.Patterns;
import io.vavr.match.annotation.Unapply;

@Patterns
public final class Box {
  public final String value;

  public Box(String value) {
    this.value = value;
  }

  @Unapply
  public static Tuple1<String> Box(Box box) {
    return new Tuple1<>(box.value);
  }
}
""",
            "demo/Main.java": """\
package demo;

public final class Main {
  public static void main(String[] args) {
    System.out.println(BoxPatterns.class.getName());
  }
}
""",
        },
    ),
    "spring-boot-config": ApSpec(
        name="spring-boot-config",
        description="Spring Boot Configuration Metadata Processor",
        ap_coords=("org.springframework.boot:spring-boot-configuration-processor:3.3.0",),
        cp_coords=(),
        processors=("org.springframework.boot.configurationprocessor.ConfigurationMetadataAnnotationProcessor",),
        release=17,
        main_class="demo.Main",
        notes="Zero-dep processor JAR; checks generated META-INF/spring-configuration-metadata.json.",
        sources={
            "org/springframework/boot/context/properties/ConfigurationProperties.java": """\
package org.springframework.boot.context.properties;

import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;

@Target({ElementType.TYPE, ElementType.METHOD})
@Retention(RetentionPolicy.RUNTIME)
public @interface ConfigurationProperties {
  String value() default "";
  String prefix() default "";
}
""",
            "demo/AppProps.java": """\
package demo;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "app.sample")
public class AppProps {
  /** Sample host name. */
  private String host = "localhost";
  /** Sample port number. */
  private int port = 8080;

  public String getHost() {
    return host;
  }

  public void setHost(String host) {
    this.host = host;
  }

  public int getPort() {
    return port;
  }

  public void setPort(int port) {
    this.port = port;
  }
}
""",
            "demo/Main.java": """\
package demo;

public final class Main {
  public static void main(String[] args) {
    AppProps p = new AppProps();
    System.out.println(p.getHost() + ":" + p.getPort());
  }
}
""",
        },
    ),
    "jmh": ApSpec(
        name="jmh",
        description="JMH Benchmark Annotation Processor",
        ap_coords=(
            "org.openjdk.jmh:jmh-generator-annprocess:1.37",
            "org.openjdk.jmh:jmh-core:1.37",
        ),
        cp_coords=(
            "org.openjdk.jmh:jmh-core:1.37",
            "net.sf.jopt-simple:jopt-simple:5.0.4",
            "org.apache.commons:commons-math3:3.6.1",
        ),
        processors=("org.openjdk.jmh.generators.BenchmarkProcessor",),
        release=17,
        main_class="demo.Main",
        notes="Verifies generated jmh_generated/* classes and META-INF/BenchmarkList.",
        sources={
            "demo/SampleBench.java": """\
package demo;

import org.openjdk.jmh.annotations.Benchmark;
import org.openjdk.jmh.annotations.Scope;
import org.openjdk.jmh.annotations.State;

@State(Scope.Thread)
public class SampleBench {
  private int value = 7;

  @Benchmark
  public int compute() {
    return value * 6;
  }
}
""",
            "demo/Main.java": """\
package demo;

public final class Main {
  public static void main(String[] args) {
    System.out.println(new SampleBench().compute());
  }
}
""",
        },
    ),
    "dagger": ApSpec(
        name="dagger",
        description="Google Dagger (@Component, @Module, @Provides, @Inject)",
        ap_coords=(
            "com.google.dagger:dagger-compiler:2.51.1",
            "com.google.dagger:dagger:2.51.1",
            "com.google.dagger:dagger-spi:2.51.1",
            "com.google.auto:auto-common:1.2.1",
            "com.google.code.findbugs:jsr305:3.0.2",
            "com.google.devtools.ksp:symbol-processing-api:1.9.20-1.0.14",
            "com.google.googlejavaformat:google-java-format:1.5",
            "com.google.guava:guava:33.3.1-jre",
            "com.google.guava:failureaccess:1.0.2",
            "com.squareup:javapoet:1.13.0",
            "com.squareup:kotlinpoet:1.11.0",
            "javax.inject:javax.inject:1",
            "jakarta.inject:jakarta.inject-api:2.0.1",
            "net.ltgt.gradle.incap:incap:0.2",
            "org.checkerframework:checker-compat-qual:2.5.5",
            "org.jetbrains.kotlin:kotlin-stdlib:1.9.20",
        ),
        cp_coords=(
            "com.google.dagger:dagger:2.51.1",
            "javax.inject:javax.inject:1",
        ),
        processors=("dagger.internal.codegen.ComponentProcessor",),
        release=17,
        main_class="demo.Main",
        notes="Use --fetch-missing if dagger/ksp/google-java-format/kotlinpoet/incap/kotlin-stdlib JARs are not cached.",
        sources={
            "demo/Greeter.java": """\
package demo;

import javax.inject.Inject;

public final class Greeter {
  private final String target;

  @Inject
  public Greeter(String target) {
    this.target = target;
  }

  public String greet() {
    return "hello " + target;
  }
}
""",
            "demo/AppModule.java": """\
package demo;

import dagger.Module;
import dagger.Provides;

@Module
public final class AppModule {
  @Provides
  static String provideTarget() {
    return "world";
  }
}
""",
            "demo/AppComponent.java": """\
package demo;

import dagger.Component;

@Component(modules = AppModule.class)
public interface AppComponent {
  Greeter greeter();
}
""",
            "demo/Main.java": """\
package demo;

public final class Main {
  public static void main(String[] args) {
    System.out.println(DaggerAppComponent.create().greeter().greet());
  }
}
""",
        },
    ),
}


# ---------------------------------------------------------------------------------------------------------------------
# Compilation and parity comparison


@dataclasses.dataclass
class CompileResult:
    ok: bool
    rc: int
    tier: str
    detail: str
    ms: float
    stdout: str
    stderr: str
    classes_dir: Path
    gensrc_dir: Path


@dataclasses.dataclass
class DiffReport:
    identical: int = 0
    differing: list[str] = dataclasses.field(default_factory=list)
    missing: list[str] = dataclasses.field(default_factory=list)
    extra: list[str] = dataclasses.field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.differing and not self.missing and not self.extra


@dataclasses.dataclass
class CaseResult:
    name: str
    mode: str
    status: str  # PASS | SKIP | FALLBACK | DIFF | COMPILE_ERROR | VERIFY_DIFF
    detail: str = ""
    javac_rc: Optional[int] = None
    redeye_rc: Optional[int] = None
    tier: str = ""
    javac_ms: float = 0.0
    redeye_ms: float = 0.0
    classes: Optional[DiffReport] = None
    gensrc: Optional[DiffReport] = None
    resources: Optional[DiffReport] = None


def parse_last_tier(text: str) -> tuple[str, str]:
    tier, reason = "?", ""
    for line in text.splitlines():
        m = re.search(r"\[redeye\] tier=(\w+)(.*)", line)
        if m:
            tier, reason = m.group(1), m.group(2).strip()
    return tier, reason


def collect_hashes(root: Path, predicate) -> dict[str, str]:
    out: dict[str, str] = {}
    if not root.is_dir():
        return out
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if predicate(rel):
            out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def diff_trees(ref_root: Path, new_root: Path, predicate) -> DiffReport:
    ref = collect_hashes(ref_root, predicate)
    new = collect_hashes(new_root, predicate)
    rep = DiffReport()
    for k in sorted(ref.keys() | new.keys()):
        if k not in new:
            rep.missing.append(k)
        elif k not in ref:
            rep.extra.append(k)
        elif ref[k] != new[k]:
            rep.differing.append(k)
        else:
            rep.identical += 1
    return rep


def load_worker_mod():
    worker_py = TOOLS / "test_bazel_worker.py"
    spec = importlib.util.spec_from_file_location("test_bazel_worker", str(worker_py))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {worker_py}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["test_bazel_worker"] = mod
    spec.loader.exec_module(mod)
    return mod


def build_common_args(
    srcs: list[Path],
    cp: list[Path],
    ap_cp: list[Path],
    processors: list[str],
    release: int,
    classes_dir: Path,
    gensrc_dir: Path,
) -> list[str]:
    args = ["--release", str(release), "-encoding", "UTF-8", "-implicit:none", "-d", str(classes_dir), "-s", str(gensrc_dir)]
    if cp:
        args += ["-cp", os.pathsep.join(map(str, cp))]
    if ap_cp:
        args += ["-processorpath", os.pathsep.join(map(str, ap_cp))]
    if processors:
        args += ["-processor", ",".join(processors)]
    args += [str(s) for s in srcs]
    return args


def run_javac(
    jdk: Path,
    srcs: list[Path],
    cp: list[Path],
    ap_cp: list[Path],
    processors: list[str],
    release: int,
    out_dir: Path,
    timeout: float,
) -> CompileResult:
    classes_dir = out_dir / "classes"
    gensrc_dir = out_dir / "gensrc"
    classes_dir.mkdir(parents=True, exist_ok=True)
    gensrc_dir.mkdir(parents=True, exist_ok=True)
    args = build_common_args(srcs, cp, ap_cp, processors, release, classes_dir, gensrc_dir)
    af = out_dir / "javac.args"
    af.write_text("\n".join(quote_arg(x) for x in args) + "\n", encoding="utf-8")
    t0 = time.perf_counter()
    try:
        r = subprocess.run(
            [str(jdk / "bin/javac"), "-J-Xmx2g", f"@{af}"],
            capture_output=True, text=True, cwd=out_dir, timeout=timeout,
        )
        ms = (time.perf_counter() - t0) * 1000
        return CompileResult(r.returncode == 0, r.returncode, "javac", "", ms, r.stdout, r.stderr, classes_dir, gensrc_dir)
    except subprocess.TimeoutExpired:
        ms = (time.perf_counter() - t0) * 1000
        return CompileResult(False, -1, "javac", f"timeout after {timeout:.0f}s", ms, "", "", classes_dir, gensrc_dir)


def run_redeye_cli(
    redeye: Path,
    jdk: Path,
    srcs: list[Path],
    cp: list[Path],
    ap_cp: list[Path],
    processors: list[str],
    release: int,
    out_dir: Path,
    timeout: float,
) -> CompileResult:
    classes_dir = out_dir / "classes"
    gensrc_dir = out_dir / "gensrc"
    classes_dir.mkdir(parents=True, exist_ok=True)
    gensrc_dir.mkdir(parents=True, exist_ok=True)
    args = ["--verbose", *build_common_args(srcs, cp, ap_cp, processors, release, classes_dir, gensrc_dir)]
    af = out_dir / "redeye.args"
    af.write_text("\n".join(quote_arg(x) for x in args) + "\n", encoding="utf-8")
    env = {**os.environ, "JAVA_HOME": str(jdk), "REDEYE_TRACE": "1"}
    t0 = time.perf_counter()
    p = subprocess.Popen(
        [str(redeye), f"@{af}"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        env=env, cwd=out_dir, start_new_session=True,
    )
    try:
        out, err = p.communicate(timeout=timeout)
        rc = p.returncode
    except subprocess.TimeoutExpired:
        kill_process_tree(p)
        out, err = p.communicate()
        ms = (time.perf_counter() - t0) * 1000
        return CompileResult(False, -1, "?", f"timeout after {timeout:.0f}s", ms, out or "", err or "", classes_dir, gensrc_dir)
    ms = (time.perf_counter() - t0) * 1000
    tier, detail = parse_last_tier(err + "\n" + out)
    return CompileResult(rc == 0, rc, tier, detail, ms, out, err, classes_dir, gensrc_dir)


def run_redeye_worker(
    redeye: Path,
    jdk: Path,
    label: str,
    srcs: list[Path],
    cp: list[Path],
    ap_cp: list[Path],
    processors: list[str],
    release: int,
    out_dir: Path,
    timeout: float,
) -> CompileResult:
    wp = load_worker_mod()
    classes_dir = out_dir / "classes"
    gensrc_dir = out_dir / "gensrc"
    classes_dir.mkdir(parents=True, exist_ok=True)
    gensrc_dir.mkdir(parents=True, exist_ok=True)
    jar = out_dir / "output.jar"
    args = [
        "--verbose",
        "--output", str(jar),
        "--output_header", str(out_dir / "header.jar"),
        "--output_deps_proto", str(out_dir / "deps.jdeps"),
        f"--target_label=//ap_parity:{label}",
        *build_common_args(srcs, cp, ap_cp, processors, release, classes_dir, gensrc_dir),
    ]
    af = out_dir / "worker.args"
    af.write_text("\n".join(quote_arg(x) for x in args) + "\n", encoding="utf-8")
    env = {**os.environ, "JAVA_HOME": str(jdk), "REDEYE_TRACE": "1"}
    log = out_dir / "worker.stderr"
    timed_out = []
    with open(log, "wb") as err_f:
        p = subprocess.Popen(
            [str(redeye), "--persistent_worker"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err_f,
            env=env, cwd=out_dir, start_new_session=True,
        )
        timer = threading.Timer(timeout, lambda: (timed_out.append(1), kill_process_tree(p)))
        timer.start()
        t0 = time.perf_counter()
        raw = None
        try:
            assert p.stdin is not None and p.stdout is not None
            req = wp.WorkRequest(arguments=[f"@{af}"], request_id=1)
            p.stdin.write(wp.write_delimited(wp.encode_work_request(req)))
            p.stdin.flush()
            raw = wp.read_delimited_stream(p.stdout)
        except (OSError, EOFError, ValueError):
            pass
        ms = (time.perf_counter() - t0) * 1000
        try:
            if p.stdin:
                p.stdin.close()
            p.wait(timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            kill_process_tree(p)
            p.wait()
        timer.cancel()
    err_text = log.read_text(errors="replace") if log.is_file() else ""
    if raw is None:
        why = f"timeout after {timeout:.0f}s" if timed_out else f"worker exited ({p.returncode})"
        return CompileResult(False, -1, "?", why, ms, "", err_text, classes_dir, gensrc_dir)
    resp = wp.decode_work_response(raw)
    if jar.is_file():
        try:
            with zipfile.ZipFile(jar) as z:
                z.extractall(classes_dir)
        except (OSError, zipfile.BadZipFile) as e:
            return CompileResult(False, resp.exit_code, "?", f"bad jar: {e}", ms, resp.output, err_text, classes_dir, gensrc_dir)
    tier, detail = parse_last_tier(resp.output + "\n" + err_text)
    return CompileResult(resp.exit_code == 0, resp.exit_code, tier, detail, ms, resp.output, err_text, classes_dir, gensrc_dir)


def run_verify(jdk: Path, classes_dir: Path, cp: list[Path], main_class: str, timeout: float) -> tuple[int, str, str]:
    full_cp = os.pathsep.join(map(str, [classes_dir, *cp]))
    args = ["-Xverify:all", "-cp", full_cp, main_class]
    with tempfile.TemporaryDirectory(prefix="ap-verify-") as tmp:
        af = Path(tmp) / "verify.args"
        af.write_text("\n".join(quote_arg(x) for x in args) + "\n", encoding="utf-8")
        r = subprocess.run(
            [str(jdk / "bin/java"), f"@{af}"],
            capture_output=True, text=True, timeout=timeout,
        )
    return r.returncode, r.stdout, r.stderr


def resolve_spec_jars(
    spec: ApSpec,
    roots: list[Path],
    mirror_url: str,
    fetch: bool,
) -> tuple[list[Path], list[Path], list[str]]:
    missing: list[str] = []

    def resolve_one(coord: str) -> Optional[Path]:
        p = find_jar(coord, roots, mirror_url, fetch=False)
        if p is not None:
            return p
        ga, _, _ = coord.rpartition(":")
        for alt_ver in spec.alt_coords.get(ga, ()):
            p = find_jar(f"{ga}:{alt_ver}", roots, mirror_url, fetch=False)
            if p is not None:
                return p
        if fetch:
            return find_jar(coord, roots, mirror_url, fetch=True)
        missing.append(coord)
        return None

    ap_paths: list[Path] = []
    for c in spec.ap_coords:
        p = resolve_one(c)
        if p is not None:
            ap_paths.append(p)
    cp_paths: list[Path] = []
    for c in spec.cp_coords:
        p = resolve_one(c)
        if p is not None:
            cp_paths.append(p)
    return ap_paths, cp_paths, list(dict.fromkeys(missing))


def run_case(
    name: str,
    mode: str,
    srcs: list[Path],
    cp: list[Path],
    ap_cp: list[Path],
    processors: list[str],
    release: int,
    main_class: str,
    a: argparse.Namespace,
    work_dir: Path,
) -> CaseResult:
    case_dir = work_dir / f"{name}-{mode}"
    ref_out = case_dir / "javac"
    new_out = case_dir / "redeye"
    ref = run_javac(a.jdk, srcs, cp, ap_cp, processors, release, ref_out, a.timeout)
    if a.control:
        new = run_javac(a.jdk, srcs, cp, ap_cp, processors, release, new_out, a.timeout)
        new = dataclasses.replace(new, tier="control")
    elif mode == "worker":
        new = run_redeye_worker(a.redeye, a.jdk, name, srcs, cp, ap_cp, processors, release, new_out, a.timeout)
    else:
        new = run_redeye_cli(a.redeye, a.jdk, srcs, cp, ap_cp, processors, release, new_out, a.timeout)

    res = CaseResult(
        name=name,
        mode=mode,
        status="PASS",
        javac_rc=ref.rc,
        redeye_rc=new.rc,
        tier=new.tier,
        javac_ms=round(ref.ms, 1),
        redeye_ms=round(new.ms, 1),
    )
    if not ref.ok or not new.ok:
        res.status = "COMPILE_ERROR"
        res.detail = f"javac rc={ref.rc} ({ref.detail or ref.stderr.strip()[:200]}); redeye rc={new.rc} ({new.detail or new.stderr.strip()[:200]})"
        return res

    res.classes = diff_trees(ref.classes_dir, new.classes_dir, lambda rel: rel.endswith(".class"))
    res.resources = diff_trees(ref.classes_dir, new.classes_dir, lambda rel: not rel.endswith(".class"))
    res.gensrc = diff_trees(ref.gensrc_dir, new.gensrc_dir, lambda _rel: True)

    if not a.control and new.tier not in NATIVE_AP_TIERS:
        res.status = "FALLBACK"
        res.detail = f"tier={new.tier} {new.detail}"
        return res
    if not (res.classes.ok and res.resources.ok and res.gensrc.ok):
        res.status = "DIFF"
        parts = []
        if not res.classes.ok:
            parts.append(f"classes(diff={len(res.classes.differing)},miss={len(res.classes.missing)},extra={len(res.classes.extra)})")
        if not res.resources.ok:
            parts.append(f"res(diff={len(res.resources.differing)},miss={len(res.resources.missing)},extra={len(res.resources.extra)})")
        if not res.gensrc.ok:
            parts.append(f"gensrc(diff={len(res.gensrc.differing)},miss={len(res.gensrc.missing)},extra={len(res.gensrc.extra)})")
        res.detail = ", ".join(parts)
        return res

    if a.verify and main_class:
        r_rc, r_out, r_err = run_verify(a.jdk, ref.classes_dir, cp, main_class, a.timeout)
        n_rc, n_out, n_err = run_verify(a.jdk, new.classes_dir, cp, main_class, a.timeout)
        if (r_rc, r_out) != (n_rc, n_out):
            res.status = "VERIFY_DIFF"
            res.detail = f"javac({r_rc})={r_out.strip()!r} vs redeye({n_rc})={n_out.strip()!r} err={n_err.strip()[:120]!r}"
            return res
    return res


def cmd_list(roots: list[Path], mirror_url: str) -> int:
    print(f"jar-roots: {', '.join(str(r) for r in roots)}")
    print(f"gradle-root: {GRADLE_ROOT}")
    print(f"maven-mirror: {mirror_url}")
    print(f"detected-jdk: {detect_jdk()}\n")
    for spec in SPECS.values():
        _, _, missing = resolve_spec_jars(spec, roots, mirror_url, fetch=False)
        state = "CACHED" if not missing else f"MISSING({len(missing)})"
        print(f"{spec.name:<20} {state:<12} {spec.description}")
        print(f"  processors: {', '.join(spec.processors)}")
        print(f"  ap_coords:  {', '.join(spec.ap_coords)}")
        if spec.cp_coords:
            print(f"  cp_coords:  {', '.join(spec.cp_coords)}")
        if spec.alt_coords:
            alts = "; ".join(f"{k}: {', '.join(v)}" for k, v in spec.alt_coords.items())
            print(f"  alt_vers:   {alts}")
        if missing:
            print(f"  missing:    {', '.join(missing)}")
        if spec.notes:
            print(f"  note:       {spec.notes}")
        print()
    return 0


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="list built-in AP specs, coordinates, and local cache status")
    ap.add_argument("--only", nargs="*", metavar="NAME", help="built-in AP cases to run (default: all)")
    ap.add_argument("--sources", type=Path, default=None, help="custom mode: compile all *.java under this directory instead of built-in fixtures")
    ap.add_argument("--cp", default="", help="custom mode: classpath entries separated by os.pathsep")
    ap.add_argument("--processorpath", default="", help="custom mode: annotation processor path entries separated by os.pathsep")
    ap.add_argument("--processor", default="", help="custom mode: comma-separated processor class names")
    ap.add_argument("--release", type=int, default=17, help="custom mode: --release N (default: 17)")
    ap.add_argument("--main-class", default="", help="custom mode: main class for --verify")
    ap.add_argument("--redeye", type=Path, default=default_redeye_bin(), help="redeye binary path (or $REDEYE_BIN)")
    ap.add_argument("--jdk", type=Path, default=detect_jdk(), help="JDK home (defaults to $JAVA_HOME or auto-detected JDK 24 / newest installed)")
    ap.add_argument("--allow-any-jdk", action="store_true", help="allow non-JDK-24 installations for smoke checks")
    ap.add_argument("--mode", choices=("cli", "worker", "both"), default="cli", help="run redeye via CLI, --persistent_worker, or both")
    ap.add_argument("--control", action="store_true", help="run javac on both sides to verify the harness")
    ap.add_argument("--verify", action="store_true", help="run java -Xverify:all on Main for both outputs and compare stdout")
    ap.add_argument("--settings", type=Path, default=None, help="Maven settings.xml path")
    ap.add_argument("--maven-mirror", default=None, help=f"Maven mirror URL for --fetch-missing (default: settings.xml, $MAVEN_BASE, or {DEFAULT_MAVEN_BASE})")
    ap.add_argument("--fetch-missing", action="store_true", help="download missing AP/CP JARs from the configured Maven mirror (offline by default)")
    ap.add_argument("--strict-missing", action="store_true", help="treat missing JARs as failure (exit 1) instead of SKIP")
    ap.add_argument("--timeout", type=float, default=180, help="per-compile timeout in seconds")
    ap.add_argument("--work", type=Path, default=None, help="output directory (default: temporary directory)")
    ap.add_argument("--keep-tmp", action="store_true", help="preserve temporary work directory after exit")
    ap.add_argument("--json", type=Path, default=None, help="write JSON report to this path")
    return ap.parse_args()


def main() -> int:
    a = parse_args()
    roots = jar_roots(a.settings)
    mirror_url = resolve_maven_mirror(a.settings, a.maven_mirror)
    if a.list:
        return cmd_list(roots, mirror_url)

    jdk_javac = a.jdk / "bin/javac"
    if not jdk_javac.is_file():
        print(f"javac not found at {jdk_javac}", file=sys.stderr)
        return 2
    ver = subprocess.run([str(a.jdk / "bin/java"), "-version"], capture_output=True, text=True).stderr
    if '"24' not in ver and not a.allow_any_jdk:
        print(f"--jdk must be JDK 24 (pass --allow-any-jdk to override): {ver.strip().splitlines()[0] if ver.strip() else a.jdk}", file=sys.stderr)
        return 2
    if not a.control and not a.redeye.is_file():
        print(f"no redeye binary at {a.redeye} (pass --redeye or --control)", file=sys.stderr)
        return 2

    modes = ("cli", "worker") if a.mode == "both" else (a.mode,)
    created_tmp = a.work is None
    work_dir = a.work.resolve() if a.work else Path(tempfile.mkdtemp(prefix="redeye-ap-parity-"))
    work_dir.mkdir(parents=True, exist_ok=True)
    results: list[CaseResult] = []
    try:
        if a.sources is not None:
            if not a.sources.is_dir():
                print(f"missing --sources dir: {a.sources}", file=sys.stderr)
                return 2
            srcs = sorted(p for p in a.sources.rglob("*.java") if p.name != "module-info.java")
            cp = [Path(x) for x in a.cp.split(os.pathsep) if x]
            ap_cp = [Path(x) for x in a.processorpath.split(os.pathsep) if x]
            procs = [x.strip() for x in a.processor.split(",") if x.strip()]
            for mode in modes:
                results.append(run_case("custom", mode, srcs, cp, ap_cp, procs, a.release, a.main_class, a, work_dir))
        else:
            names = a.only or list(SPECS)
            unknown = [n for n in names if n not in SPECS]
            if unknown:
                print(f"unknown AP specs {unknown}; known: {', '.join(SPECS)}", file=sys.stderr)
                return 2
            for name in names:
                spec = SPECS[name]
                try:
                    ap_paths, cp_paths, missing = resolve_spec_jars(spec, roots, mirror_url, a.fetch_missing)
                except RuntimeError as e:
                    for mode in modes:
                        results.append(CaseResult(name=name, mode=mode, status="SKIP", detail=str(e)))
                    continue
                if missing:
                    for mode in modes:
                        results.append(CaseResult(name=name, mode=mode, status="SKIP", detail=f"missing JAR(s): {', '.join(missing)}"))
                    continue
                src_dir = work_dir / f"src-{name}"
                srcs = []
                for rel, body in spec.sources.items():
                    p = src_dir / rel
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_text(body, encoding="utf-8")
                    srcs.append(p)
                for mode in modes:
                    results.append(run_case(name, mode, srcs, cp_paths, ap_paths, list(spec.processors), spec.release, spec.main_class, a, work_dir))
    finally:
        if created_tmp and not a.keep_tmp:
            shutil.rmtree(work_dir, ignore_errors=True)

    print(f"{'case':<20} {'mode':<7} {'status':<13} {'tier':<9} {'cls':<8} {'gen':<8} {'res':<8} detail")
    for r in results:
        cls_s = f"{r.classes.identical}/{'ok' if r.classes.ok else 'DIFF'}" if r.classes else "-"
        gen_s = f"{r.gensrc.identical}/{'ok' if r.gensrc.ok else 'DIFF'}" if r.gensrc else "-"
        res_s = f"{r.resources.identical}/{'ok' if r.resources.ok else 'DIFF'}" if r.resources else "-"
        print(f"{r.name:<20} {r.mode:<7} {r.status:<13} {r.tier:<9} {cls_s:<8} {gen_s:<8} {res_s:<8} {r.detail}")

    if a.json is not None:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps([dataclasses.asdict(r) for r in results], indent=2) + "\n", encoding="utf-8")

    bad = any(
        r.status in ("FALLBACK", "DIFF", "COMPILE_ERROR", "VERIFY_DIFF")
        or (a.strict_missing and r.status == "SKIP")
        for r in results
    )
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
