#!/usr/bin/env python3
"""Run the real unit tests of open-source Java repos against redeye's classes, next to javac's.

For each repo under --oss-root:
  1. main sources -> javac (reference classes) and -> redeye --persistent_worker (a jar);
  2. test sources -> javac against the REFERENCE classes, once;
  3. the same test classes run on JDK 24 with -Xverify:all, first on the reference classes, then on redeye's;
  4. a test that passes with javac's classes and does not pass with redeye's is a regression. Tests that fail with
     javac's classes are baseline failures, tests that differ between two javac runs are flaky; neither counts.

The tier shown is the LAST one the worker reports. Normal/Hotish means that redeye's helper JVM (javac) made the
classes; such a row says FALLBACK and proves nothing about redeye's own bytecode.

    tools/oss_junit_test.py                      all repos
    tools/oss_junit_test.py --only re2j gson     some of them (--list shows the names)
    tools/oss_junit_test.py --ref-only           the javac side only
    tools/oss_junit_test.py --control            use javac's classes in place of redeye's: must report 0 regressions
    tools/oss_junit_test.py --skip-fallback      no test run for repos that fell back (saves minutes on guava)
    tools/oss_junit_test.py --only gson --tests JsonParserTest    only test classes that match a regex
    tools/oss_junit_test.py --check-deps         audit checkouts and cached Maven JARs (no builds)

javac output, compiled tests and reference results are cached by content under --work; logs and full results are in
<work>/runs/<repo>/. Nothing is written into the checkouts. Offline by default: jars come from local caches
(respecting ~/.m2/settings.xml <localRepository>); pass --fetch-missing to download missing jars from the configured
mirror (settings.xml <mirror>, $MAVEN_BASE, or https://maven-central.storage-download.googleapis.com/maven2/).
Exit code: 0 no regressions and all native, 1 regressions/fallbacks/errors, 2 bad setup.
"""

from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import dataclasses
import glob
import gzip
import hashlib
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
from typing import Callable, Optional

sys.dont_write_bytecode = True
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import test_bazel_worker as wp  # noqa: E402  (the Bazel worker protobuf codec)

HELPERS = TOOLS / "oss_junit"
NATIVE_TIERS = ("Hottest", "Hot")
HOME = Path.home()
DEFAULT_MAVEN_BASE = "https://maven-central.storage-download.googleapis.com/maven2/"
GRADLE_ROOT = Path(os.environ.get("GRADLE_USER_HOME", str(HOME / ".gradle"))) / "caches/modules-2/files-2.1"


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
    ns = ""
    if root.tag.startswith("{"):
        ns = root.tag.split("}", 1)[0] + "}"
    local_repo: Optional[Path] = None
    lr_text = root.findtext(f"{ns}localRepository")
    if lr_text and lr_text.strip():
        local_repo = Path(_expand_m2_expr(lr_text))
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


def _default_jar_roots() -> list[Path]:
    roots: list[Path] = []
    if os.environ.get("REDEYE_M2_REPO"):
        roots.append(Path(os.environ["REDEYE_M2_REPO"]).expanduser())
    local_repo, _ = parse_m2_settings()
    if local_repo is not None:
        roots.append(local_repo)
    roots.append(Path(os.environ.get("MAVEN_USER_HOME", str(HOME / ".m2"))) / "repository")
    roots.append(HOME / ".cache/langserve-tools/m2")
    # Preserve order while deduplicating.
    out: list[Path] = []
    seen: set[Path] = set()
    for r in roots:
        if r not in seen:
            seen.add(r)
            out.append(r)
    return out


def resolve_maven_mirror(settings_path: Optional[Path] = None) -> str:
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


def default_oss_root() -> Path:
    if os.environ.get("REDEYE_OSS_ROOT"):
        return Path(os.environ["REDEYE_OSS_ROOT"]).expanduser()
    work_repos = Path(os.environ.get("REDEYE_WORK", str(HOME / "redeye-work"))).expanduser() / "repos"
    if work_repos.is_dir():
        return work_repos
    legacy = HOME / "oss-parity"
    if legacy.is_dir():
        return legacy
    return work_repos


def default_redeye_bin() -> Path:
    if os.environ.get("REDEYE_BIN"):
        return Path(os.environ["REDEYE_BIN"]).expanduser()
    return TOOLS.parent / "build/redeye"


def repo_dir(oss: Path, *names: str) -> Path:
    """Resolve a repo checkout directory across case-sensitive Linux filesystems."""
    for n in names:
        p = oss / n
        if p.is_dir():
            return p
    return oss / names[0]


JAR_ROOTS: list[Path] = _default_jar_roots()
MAVEN_MIRROR: str = resolve_maven_mirror()
FETCH_MISSING: bool = False


class Setup(Exception):
    """The reference side cannot be built; the repo is reported as an error."""


# ---------------------------------------------------------------------------------------------------------------------
# jars


def _fetch_jar(coord: str, rel_path: str, dst: Path) -> Path:
    url = MAVEN_MIRROR + rel_path
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + ".part")
    try:
        with urllib.request.urlopen(url, timeout=60) as resp:
            tmp.write_bytes(resp.read())
        tmp.replace(dst)
        return dst
    except (OSError, urllib.error.URLError) as e:
        tmp.unlink(missing_ok=True)
        raise Setup(f"failed to fetch {coord} from {url}: {e}") from e


def find_jar(coord: str) -> Path:
    group, art, ver = coord.split(":")
    rel = f"{group.replace('.', '/')}/{art}/{ver}/{art}-{ver}.jar"
    cands = [r / rel for r in JAR_ROOTS]
    cands += [Path(p) for p in glob.glob(str(GRADLE_ROOT / group / art / ver / "*" / f"{art}-{ver}.jar"))]
    for c in cands:
        if c.is_file():
            return c
    if FETCH_MISSING:
        return _fetch_jar(coord, rel, JAR_ROOTS[0] / rel)
    raise Setup(f"jar not on this machine: {coord}")


def jars(*coords: str) -> list[Path]:
    return [find_jar(c) for c in coords]


JUNIT4 = ("junit:junit:4.13.2", "org.hamcrest:hamcrest-core:1.3")
JUNIT5 = tuple(
    [f"org.junit.jupiter:junit-jupiter-{m}:5.14.4" for m in ("api", "engine", "params")]
    + [f"org.junit.platform:junit-platform-{m}:1.14.4" for m in ("commons", "engine", "launcher")]
    + ["org.opentest4j:opentest4j:1.3.0", "org.apiguardian:apiguardian-api:1.1.2"]
)
JUNIT6 = tuple(
    [f"org.junit.jupiter:junit-jupiter-{m}:6.1.3" for m in ("api", "engine", "params")]
    + [f"org.junit.platform:junit-platform-{m}:6.1.3" for m in ("commons", "engine", "launcher")]
    + ["org.opentest4j:opentest4j:1.3.0", "org.apiguardian:apiguardian-api:1.1.2", "org.jspecify:jspecify:1.0.1"]
)
MOCKITO5 = (
    "org.mockito:mockito-core:5.25.0",
    "net.bytebuddy:byte-buddy:1.18.16",
    "net.bytebuddy:byte-buddy-agent:1.18.17",
    "org.objenesis:objenesis:3.3",
)
GUAVA_JARS = (
    "com.google.guava:guava:33.8.0-jre",
    "com.google.guava:failureaccess:1.0.3",
)
ANNOS = (
    "org.jspecify:jspecify:1.0.1",
    "com.google.errorprone:error_prone_annotations:2.52.0",
    "com.google.j2objc:j2objc-annotations:3.1",
)


# ---------------------------------------------------------------------------------------------------------------------
# targets


@dataclasses.dataclass
class Target:
    name: str
    main_srcs: list[Path]
    main_flags: list[str]
    main_cp: list[Path]
    test_srcs: list[Path]
    test_cp: list[Path]
    cwd: Path  # copied; the tests run in the copy
    mode: str  # junit4 | platform
    include: str = r".*"  # full match on the binary class name
    exclude: str = r"(?!)"
    main_res: list[Path] = dataclasses.field(default_factory=list)
    test_res: list[Path] = dataclasses.field(default_factory=list)
    test_flags: list[str] = dataclasses.field(default_factory=list)
    modular: bool = False  # main_srcs hold a module-info.java, and main_cp is a module path
    jvm: list[str] = dataclasses.field(default_factory=list)
    shards: int = 1
    excluded: list[tuple[str, str]] = dataclasses.field(default_factory=list)  # (what, why): shown in the report
    main_ap: list[Path] = dataclasses.field(default_factory=list)
    main_processors: list[str] = dataclasses.field(default_factory=list)
    test_ap: list[Path] = dataclasses.field(default_factory=list)
    test_processors: list[str] = dataclasses.field(default_factory=list)
    ref_hang: Optional[float] = None


SUREFIRE = r"(?:.*\.)?(?:Test[^.$]*|[^.$]*Test|[^.$]*Tests|[^.$]*TestCase)"
NO_MODULE = ("module-info.java",)


def java_files(root: Path, skip: tuple[str, ...] = NO_MODULE) -> list[Path]:
    if not root.is_dir():
        raise Setup(f"missing source dir {root}")
    return sorted(p for p in root.rglob("*.java") if p.name not in skip)


def drop(srcs: list[Path], why: dict[str, str]) -> tuple[list[Path], list[tuple[str, str]]]:
    """Removes the test sources whose path ends with a key of `why`."""
    keep, out = [], []
    for s in srcs:
        k = next((k for k in why if s.as_posix().endswith(k)), None)
        if k is None:
            keep.append(s)
        else:
            out.append((k, why[k]))
    missing = set(why) - {k for k, _ in out}
    if missing:
        raise Setup(f"exclusions that match no file: {sorted(missing)}")
    return keep, out


def t_re2j(b: "Builder") -> Target:
    r = b.oss / "re2j"
    return Target(
        "re2j", java_files(r / "java"), ["--release", "8"], jars("org.jspecify:jspecify:1.0.1"),
        java_files(r / "javatests"),
        jars(*JUNIT4, "com.google.testparameterinjector:test-parameter-injector:1.18", "com.google.truth:truth:1.4.4",
             "org.yaml:snakeyaml:2.2", *GUAVA_JARS, "com.google.errorprone:error_prone_annotations:2.52.0"),
        r, "junit4", test_res=[r / "testdata"], shards=2,
    )


def t_json_java(b: "Builder") -> Target:
    r = b.oss / "JSON-java"
    return Target(
        "JSON-java", java_files(r / "src/main/java"), ["-source", "8", "-target", "8"], [],
        java_files(r / "src/test/java"),
        jars(*JUNIT4, "com.jayway.jsonpath:json-path:2.9.0", "net.minidev:json-smart:2.5.0",
             "net.minidev:accessors-smart:2.5.0", "org.ow2.asm:asm:9.6", "org.slf4j:slf4j-api:2.0.11",
             "org.mockito:mockito-core:4.2.0", "net.bytebuddy:byte-buddy:1.12.4", "net.bytebuddy:byte-buddy-agent:1.12.4",
             "org.objenesis:objenesis:3.2"),
        r, "junit4", include=SUREFIRE, test_res=[r / "src/test/resources"],
        jvm=["-Dnet.bytebuddy.experimental=true"],
    )


def t_commons_cli(b: "Builder") -> Target:
    r = b.oss / "commons-cli"
    return Target(
        "commons-cli", java_files(r / "src/main/java"), ["--release", "8"], [], java_files(r / "src/test/java"),
        jars(*JUNIT5, *MOCKITO5, "org.junit-pioneer:junit-pioneer:1.9.1", "commons-io:commons-io:2.22.0",
             "org.apache.commons:commons-text:1.15.0", "org.apache.commons:commons-lang3:3.20.0"),
        r, "platform", include=SUREFIRE, test_res=[r / "src/test/resources"],
        jvm=[f"-javaagent:{find_jar(MOCKITO5[0])}"],
    )


def t_jackson(b: "Builder") -> Target:
    r = b.oss / "jackson-annotations"
    return Target(
        "jackson-annotations", java_files(r / "src/main/java"), ["--release", "8"], [], java_files(r / "src/test/java"),
        jars(*JUNIT5), r, "platform", include=SUREFIRE, main_res=[r / "src/main/resources"],
    )


def t_fastcsv(b: "Builder") -> Target:
    lib = b.oss / "FastCSV/lib"
    srcs = [f for d in ("common", "test", "intTest") for f in java_files(lib / "src" / d / "java")]
    return Target(
        "FastCSV", java_files(lib / "src/main/java"), ["--release", "17"], [], srcs,
        jars(*JUNIT6, "org.assertj:assertj-core:3.27.7", "net.bytebuddy:byte-buddy:1.18.3",
             "tools.jackson.dataformat:jackson-dataformat-yaml:3.3.0", "tools.jackson.core:jackson-databind:3.3.0",
             "tools.jackson.core:jackson-core:3.3.0", "com.fasterxml.jackson.core:jackson-annotations:2.23",
             "org.snakeyaml:snakeyaml-engine:3.0.1"),
        lib, "platform", exclude=r".*\$\d.*", test_res=[lib / "src/intTest/resources"],
    )


def t_commons_codec(b: "Builder") -> Target:
    r = b.oss / "commons-codec"
    return Target(
        "commons-codec", java_files(r / "src/main/java"), ["--release", "8"], [], java_files(r / "src/test/java"),
        jars(*JUNIT5, "org.junit-pioneer:junit-pioneer:1.9.1", "commons-io:commons-io:2.22.0",
             "org.apache.commons:commons-lang3:3.20.0"),
        r, "platform", include=SUREFIRE, exclude=r".*PerformanceTest",
        main_res=[r / "src/main/resources"], test_res=[r / "src/test/resources"], shards=2,
        excluded=[("*PerformanceTest", "excluded by the repo's own surefire config")],
    )


def t_gson(b: "Builder") -> Target:
    r = b.oss / "gson/gson"
    ver = re.search(r"<artifactId>gson-parent</artifactId>\s*<version>([^<]+)", (r / "pom.xml").read_text())
    gen = b.templated("gson", r / "src/main/java-templates", {"${project.version}": ver.group(1) if ver else "0-SNAPSHOT"})
    tests, out = drop(java_files(r / "src/test/java"), {
        "com/google/gson/functional/EnumWithObfuscatedTest.java":
            "its test class must be processed by ProGuard (com.guardsquare:proguard-base:7.10.0 is not on disk)",
    })
    return Target(
        "gson", java_files(r / "src/main/java") + java_files(gen), ["--release", "8"],
        jars("com.google.errorprone:error_prone_annotations:2.52.0"), tests,
        jars(*JUNIT4, "com.google.truth:truth:1.4.5", "com.google.guava:guava-testlib:33.8.0-jre", *GUAVA_JARS,
             "com.google.testparameterinjector:test-parameter-injector:1.25", "org.yaml:snakeyaml:2.2",
             "org.jspecify:jspecify:1.0.1"),
        r, "junit4", include=SUREFIRE, main_res=[r / "src/main/resources"], test_res=[r / "src/test/resources"], shards=2,
        excluded=out,
    )


def t_slf4j(b: "Builder") -> Target:
    r = b.oss / "slf4j/slf4j-api"
    return Target(
        "slf4j-api", java_files(r / "src/main/java"), ["--release", "11"], [], java_files(r / "src/test/java"),
        jars(*JUNIT4), r, "junit4", include=SUREFIRE, exclude=r".*\.(AllTest|PackageTest)",
    )


GUAVA_FLAGS = ["-source", "8", "-target", "8", "-parameters"]
GUAVA_JVM = ["-Duser.language=hi", "-Duser.country=IN", "--add-opens=java.base/java.lang=ALL-UNNAMED",
             "--add-opens=java.base/java.util=ALL-UNNAMED", "--add-opens=java.base/sun.security.jca=ALL-UNNAMED"]
GUAVA_TEST_JARS = (*JUNIT4, "com.google.testparameterinjector:test-parameter-injector:1.22", "org.yaml:snakeyaml:2.2",
                   "com.google.truth:truth:1.4.5", "com.google.code.findbugs:jsr305:3.0.2")
GUAVA_SKIP = r".*PackageSanityTest|.*Tester|.*\$\d+"
GUAVA_SKIP_WHY = [("*PackageSanityTest, *Tester, anonymous classes", "excluded by the repo's own surefire config")]


def t_guava(b: "Builder") -> Target:
    g = b.oss / "guava"
    deps = jars("com.google.guava:failureaccess:1.0.3", *ANNOS)
    guava = b.javac_jar("guava-main", java_files(g / "guava/src"), GUAVA_FLAGS, deps)
    testlib = b.javac_jar("guava-testlib", java_files(g / "guava-testlib/src"), GUAVA_FLAGS, [guava, *deps, *jars(*JUNIT4)])
    return Target(
        "guava", java_files(g / "guava/src"), GUAVA_FLAGS, deps, java_files(g / "guava-tests/test"),
        [testlib] + jars(*GUAVA_TEST_JARS, "org.mockito:mockito-core:4.11.0", "net.bytebuddy:byte-buddy:1.12.19",
                         "net.bytebuddy:byte-buddy-agent:1.12.19", "org.objenesis:objenesis:3.3", "com.google.jimfs:jimfs:1.3.1"),
        g / "guava-tests", "junit4", exclude=GUAVA_SKIP,
        test_flags=["--add-exports", "java.base/sun.security.jca=ALL-UNNAMED"], test_res=[g / "guava-tests/test"], jvm=[*GUAVA_JVM, "-Dnet.bytebuddy.experimental=true"], shards=4,
        excluded=GUAVA_SKIP_WHY,
    )


def t_guava_testlib(b: "Builder") -> Target:
    g = b.oss / "guava"
    guava = b.javac_jar("guava-main", java_files(g / "guava/src"), GUAVA_FLAGS,
                        jars("com.google.guava:failureaccess:1.0.3", *ANNOS))
    return Target(
        "guava-testlib", java_files(g / "guava-testlib/src"), GUAVA_FLAGS,
        [guava, *jars("com.google.guava:failureaccess:1.0.3", *ANNOS, *JUNIT4)],
        java_files(g / "guava-testlib/test"), jars(*GUAVA_TEST_JARS), g / "guava-testlib", "junit4",
        exclude=GUAVA_SKIP, jvm=GUAVA_JVM, excluded=GUAVA_SKIP_WHY,
    )


class JUnitRepo:
    """junit-framework's modules, each compiled by javac into a jar with its resources, the way its Gradle build does."""

    ANN = ("org.apiguardian:apiguardian-api:1.1.2", "org.jspecify:jspecify:1.0.1")
    KOTLIN = ("org.jetbrains.kotlin:kotlin-stdlib:2.4.21", "org.jetbrains.kotlin:kotlin-reflect:2.4.21",
              "org.jetbrains.kotlinx:kotlinx-coroutines-core-jvm:1.11.0", "org.jetbrains:annotations:13.0")
    REPORTING = tuple(f"org.opentest4j.reporting:open-test-reporting-{m}:0.3.0"
                      for m in ("events", "schema", "tooling-core", "tooling-spi"))
    # module -> (module deps, jar deps), in build order
    MODULES: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
        "junit-platform-commons": ((), KOTLIN),
        "junit-platform-configuration-api": ((), ()),
        "junit-platform-engine": (("junit-platform-commons",), ()),
        "junit-jupiter-api": (("junit-platform-commons", "junit-platform-engine", "junit-platform-configuration-api"), KOTLIN),
        "junit-platform-launcher": (("junit-platform-engine", "junit-platform-commons", "junit-platform-configuration-api"), ()),
        "junit-jupiter-engine": (("junit-platform-engine", "junit-platform-commons", "junit-jupiter-api"), ()),
        "junit-jupiter-params": (("junit-jupiter-api", "junit-platform-commons", "junit-platform-engine"),
                                 (*KOTLIN, "de.siegmar:fastcsv:4.4.1")),
        "junit-platform-testkit": (("junit-platform-launcher", "junit-platform-engine", "junit-platform-commons"),
                                   ("org.assertj:assertj-core:3.27.7",)),
        "junit-platform-suite-api": (("junit-platform-commons",), ()),
        "junit-platform-suite-engine": (("junit-platform-suite-api", "junit-platform-launcher", "junit-platform-engine",
                                         "junit-platform-commons"), ()),
        "junit-platform-reporting": (("junit-platform-launcher", "junit-platform-engine", "junit-platform-commons"), REPORTING),
        "junit-platform-console": (("junit-platform-reporting", "junit-platform-launcher", "junit-platform-engine",
                                    "junit-platform-commons"), ("info.picocli:picocli:4.7.7", *REPORTING)),
        "junit-jupiter-migrationsupport": (("junit-jupiter-api", "junit-platform-commons"), JUNIT4),
        "junit-platform-configuration-processor": (("junit-platform-configuration-api",), (
            "jakarta.json:jakarta.json-api:2.1.3", "org.eclipse.parsson:parsson:1.1.9",
            "com.googlecode.owasp-java-html-sanitizer:owasp-java-html-sanitizer:20261110.1")),
    }
    FLAGS = ["--release", "17", "-parameters"]
    # Has a sealed class that permits one in another package, which only compiles in a named module.
    MODULAR = ("junit-jupiter-api",)

    def __init__(self, b: "Builder"):
        self.b, self.r = b, b.oss / "junit-framework"

    def sources(self, m: str) -> list[Path]:
        s = java_files(self.r / m / "src/main/java", () if m in self.MODULAR else NO_MODULE)
        if m == "junit-jupiter-api":
            s += java_files(self.gen(m) / "main")
        return s

    def gen(self, m: str) -> Path:
        return self.b.jte(self.r / m / "src/templates/resources", self.r)

    def deps(self, m: str) -> list[Path]:
        mods, js = self.MODULES[m]
        return [self.jar(d) for d in mods] + jars("org.opentest4j:opentest4j:1.3.0", *self.ANN, *js)

    def res(self, m: str) -> list[Path]:
        d = self.r / m / "src/main/resources"
        return [d] if d.is_dir() else []

    def jar(self, m: str) -> Path:
        info = (self.r / m / "src/main/java/module-info.java").read_text()
        name = re.search(r"^\s*(?:open\s+)?module\s+([\w.]+)", info, re.M).group(1)
        return self.b.javac_jar(m, self.sources(m), self.FLAGS, self.deps(m), self.res(m), m in self.MODULAR, name)

    def shadow(self) -> Path:
        """The relocated FastCSV that some tests use; its own build shades it, here it comes from the published jar."""
        src = find_jar("org.junit.jupiter:junit-jupiter-params:6.1.3")

        def make(tmp: Path) -> None:
            with zipfile.ZipFile(src) as z, zipfile.ZipFile(tmp / "shadow.jar", "w") as o:
                for n in z.namelist():
                    if n.startswith("org/junit/jupiter/params/shadow/") and n.endswith(".class"):
                        o.writestr(zipfile.ZipInfo(n, (2020, 1, 1, 0, 0, 0)), z.read(n))

        return self.b.step("shadow", sha(self.b.digest(src)), make) / "shadow.jar"

    def target(self, m: str, tests: str, include: str, shards: int) -> Target:
        others = [self.jar(x) for x in self.MODULES if x != m]
        libs = jars(
            "org.opentest4j:opentest4j:1.3.0", *self.ANN, *self.KOTLIN, *self.REPORTING, *MOCKITO5, *JUNIT4,
            "org.assertj:assertj-core:3.27.7", "org.mockito:mockito-junit-jupiter:5.25.0", "de.siegmar:fastcsv:4.4.1",
            "info.picocli:picocli:4.7.7", "com.google.jimfs:jimfs:1.3.2", *GUAVA_JARS,
            "com.gradle:develocity-testing-annotations:2.0.1", "org.apache.logging.log4j:log4j-core:2.26.1",
            "org.apache.logging.log4j:log4j-api:2.26.1", "org.apache.logging.log4j:log4j-jul:2.26.1",
            "org.apache.groovy:groovy:6.0.1", "jakarta.json:jakarta.json-api:2.1.3", "org.eclipse.parsson:parsson:1.1.9",
            "com.googlecode.owasp-java-html-sanitizer:owasp-java-html-sanitizer:20261110.1",
            "io.github.classgraph:classgraph:6.0.3", "io.github.classgraph:classgraph-base:6.0.3",
            # not classgraph-vfs: it registers a file system provider that needs JDK 25 and breaks jar file systems on 24
            "io.github.classgraph:classgraph-classpath:6.0.3",
            "org.moditect.jfrunit:jfrunit-core:1.0.0.Alpha2", "org.jooq:joox:2.0.2", "commons-io:commons-io:2.22.0",
            "org.xmlunit:xmlunit-assertj3:2.14.0", "org.xmlunit:xmlunit-placeholders:2.14.0", "org.xmlunit:xmlunit-core:2.14.0",
            "org.xmlunit:xmlunit-jakarta-jaxb-impl:2.14.0", "jakarta.xml.bind:jakarta.xml.bind-api:4.0.6",
            "jakarta.activation:jakarta.activation-api:2.1.4", "org.glassfish.jaxb:jaxb-runtime:4.0.9",
            "org.glassfish.jaxb:jaxb-core:4.0.9", "org.glassfish.jaxb:txw2:4.0.9",
            "org.eclipse.angus:angus-activation:2.0.3", "com.sun.istack:istack-commons-runtime:4.1.2",
        )
        srcs = [f for x in self.MODULES if (self.r / x / "src/testFixtures/java").is_dir()
                for f in java_files(self.r / x / "src/testFixtures/java")]
        # The API's build also generates a TestDoubleJRE fixture, which knows no version after 22.
        srcs += java_files(self.b.jte(self.r / "junit-jupiter-api/src/templates/resources/main", self.r, "TestDouble", 22))
        srcs += java_files(self.gen("junit-jupiter-api") / "testFixtures") + java_files(self.r / tests / "src/test/java")
        excluded = []
        if tests == "jupiter-tests":
            srcs += java_files(self.gen(tests) / "test")
            srcs, excluded = drop(srcs, {
                "engine/AtypicalJvmMethodNameTests.java": "uses classes from the repo's Kotlin test sources (no Kotlin compile here)",
                "engine/TestInstanceLifecycleKotlinTests.java": "uses classes from the repo's Kotlin test sources (no Kotlin compile here)",
            })
            excluded.append(("src/test/kotlin, src/test/groovy", "Kotlin and Groovy tests: the harness compiles Java only"))
        else:
            srcs += java_files(self.r / tests / "src/processStarter/java")
            excluded.append(("src/test/kotlin", "Kotlin tests: the harness compiles Java only"))
        return Target(
            m, self.sources(m), self.FLAGS, self.deps(m), srcs, [*others, *libs, self.shadow()], self.r / tests, "platform",
            include=include, modular=m in self.MODULAR, main_res=self.res(m), test_res=[self.r / tests / "src/test/resources"],
            test_flags=["-parameters"], shards=shards, excluded=excluded,
            jvm=["-Doss.engines=junit-jupiter", "-Doss.excludeTags=exclude", "-Xshare:off",
                 f"-javaagent:{find_jar(MOCKITO5[0])}", "-Dnet.bytebuddy.safe=true", "-Dnet.bytebuddy.experimental=true",
                 "-Djava.util.logging.manager=org.apache.logging.log4j.jul.LogManager",
                 "-Dlog4j2.julLoggerAdapter=org.apache.logging.log4j.jul.CoreLoggerAdapter", "-Dlog4j2.disableJmx=true",
                 "-DdevelopmentVersion=6.2.0-SNAPSHOT"],
        )


def t_jupiter_api(b: "Builder") -> Target:
    return JUnitRepo(b).target("junit-jupiter-api", "jupiter-tests", r"[^$]*Tests?", 3)


def t_platform_commons(b: "Builder") -> Target:
    return JUnitRepo(b).target("junit-platform-commons", "platform-tests", r"org\.junit\.platform\.commons\.[^$]*Tests?", 2)


def t_commons_io(b: "Builder") -> Target:
    r = repo_dir(b.oss, "commons-io")
    return Target(
        "commons-io", java_files(r / "src/main/java"), ["--release", "8"], [], java_files(r / "src/test/java"),
        jars(*JUNIT5, *MOCKITO5, "org.junit-pioneer:junit-pioneer:1.9.1", "com.google.jimfs:jimfs:1.3.2",
             "org.apache.commons:commons-lang3:3.22.0", "commons-codec:commons-codec:1.23.0",
             "org.openjdk.jmh:jmh-core:1.37", "net.sf.jopt-simple:jopt-simple:5.0.4",
             "org.apache.commons:commons-math3:3.6.1"),
        r, "platform", include=SUREFIRE, test_res=[r / "src/test/resources"],
        jvm=[f"-javaagent:{find_jar(MOCKITO5[0])}"], shards=2, ref_hang=180.0,
    )


def t_commons_lang(b: "Builder") -> Target:
    r = repo_dir(b.oss, "commons-lang")
    return Target(
        "commons-lang", java_files(r / "src/main/java"), ["--release", "8"], [], java_files(r / "src/test/java"),
        jars(*JUNIT5, *MOCKITO5, "org.junit-pioneer:junit-pioneer:1.9.1", "org.easymock:easymock:5.7.0",
             "javax.jms:javax.jms-api:2.0.1", "org.apache.commons:commons-text:1.15.0",
             "commons-io:commons-io:2.22.0", "org.openjdk.jmh:jmh-core:1.37",
             "net.sf.jopt-simple:jopt-simple:5.0.4", "org.apache.commons:commons-math3:3.6.1"),
        r, "platform", include=SUREFIRE, test_res=[r / "src/test/resources"],
        jvm=[f"-javaagent:{find_jar(MOCKITO5[0])}"], shards=2,
    )


def t_commons_pool(b: "Builder") -> Target:
    r = repo_dir(b.oss, "commons-pool")
    return Target(
        "commons-pool", java_files(r / "src/main/java"), ["--release", "17"],
        jars("cglib:cglib:3.3.0", "org.ow2.asm:asm-util:9.6", "org.ow2.asm:asm-tree:9.6",
             "org.ow2.asm:asm-analysis:9.6", "org.ow2.asm:asm:9.6"),
        java_files(r / "src/test/java"),
        jars(*JUNIT5, "org.apache.commons:commons-lang3:3.22.0"),
        r, "platform", include=SUREFIRE, test_res=[r / "src/test/resources"],
        jvm=["--add-opens=java.base/java.lang=ALL-UNNAMED"], shards=2,
    )


def t_commons_collections(b: "Builder") -> Target:
    r = repo_dir(b.oss, "commons-collections")
    return Target(
        "commons-collections", java_files(r / "src/main/java"), ["--release", "8"], [],
        java_files(r / "src/test/java"),
        jars(*JUNIT5, *MOCKITO5, "org.mockito:mockito-junit-jupiter:5.25.0",
             "org.junit-pioneer:junit-pioneer:1.9.1", "org.easymock:easymock:5.7.0",
             "org.apache.commons:commons-lang3:3.22.0", "commons-io:commons-io:2.22.0",
             "commons-codec:commons-codec:1.23.0", "com.google.guava:guava-testlib:33.7.1-jre",
             "com.google.guava:guava:33.7.1-jre", "com.google.guava:failureaccess:1.0.3",
             "org.openjdk.jmh:jmh-core:1.37", "net.sf.jopt-simple:jopt-simple:5.0.4",
             "org.apache.commons:commons-math3:3.6.1"),
        r, "platform", include=SUREFIRE, test_res=[r / "src/test/resources"],
        jvm=[f"-javaagent:{find_jar(MOCKITO5[0])}"], shards=2,
    )


def t_roaringbitmap(b: "Builder") -> Target:
    r = repo_dir(b.oss, "RoaringBitmap", "roaringbitmap")
    lib = r / "roaringbitmap"
    return Target(
        "RoaringBitmap", java_files(lib / "src/main/java"), ["--release", "8"], [],
        java_files(lib / "src/test/java"),
        jars(*JUNIT5, "com.google.guava:guava:20.0", "org.apache.commons:commons-lang3:3.4",
             "com.esotericsoftware:kryo:5.0.0-RC6", "com.fasterxml.jackson.core:jackson-databind:2.10.3",
             "org.assertj:assertj-core:3.23.1", "org.openjdk.jol:jol-core:0.16"),
        lib, "platform", include=SUREFIRE, jvm=["-Dkryo.unsafe=false"], shards=2,
        excluded=[("src/java11/main", "multi-release JAR Java 11 shim compiled separately by Gradle")],
    )


def t_vavr(b: "Builder") -> Target:
    r = repo_dir(b.oss, "vavr")
    mod = r / "vavr"
    ap = jars("io.vavr:vavr-match:1.0.0", "io.vavr:vavr-match-processor:1.0.0")
    return Target(
        "vavr", java_files(mod / "src/main/java") + java_files(mod / "src-gen/main/java"), ["--release", "21"],
        jars("io.vavr:vavr-match:1.0.0", "org.jspecify:jspecify:1.0.1"),
        java_files(mod / "src/test/java") + java_files(mod / "src-gen/test/java"),
        jars(*JUNIT6, "org.assertj:assertj-core:3.27.7", "org.openjdk.jmh:jmh-core:1.37",
             "net.sf.jopt-simple:jopt-simple:5.0.4", "org.apache.commons:commons-math3:3.6.1"),
        mod, "platform", include=SUREFIRE, test_res=[mod / "src/test/resources"], shards=2,
        main_ap=ap, main_processors=["io.vavr.match.PatternsProcessor"],
        test_ap=[*ap, *jars("org.openjdk.jmh:jmh-generator-annprocess:1.37", "org.openjdk.jmh:jmh-core:1.37")],
        test_processors=["io.vavr.match.PatternsProcessor", "org.openjdk.jmh.generators.BenchmarkProcessor"],
    )


TARGETS: dict[str, Callable[["Builder"], Target]] = {
    "re2j": t_re2j, "JSON-java": t_json_java, "commons-cli": t_commons_cli, "jackson-annotations": t_jackson,
    "FastCSV": t_fastcsv, "commons-codec": t_commons_codec, "commons-io": t_commons_io,
    "commons-lang": t_commons_lang, "commons-pool": t_commons_pool,
    "commons-collections": t_commons_collections, "RoaringBitmap": t_roaringbitmap,
    "gson": t_gson, "slf4j-api": t_slf4j, "vavr": t_vavr,
    "junit-platform-commons": t_platform_commons, "junit-jupiter-api": t_jupiter_api,
    "guava-testlib": t_guava_testlib, "guava": t_guava,
}


# ---------------------------------------------------------------------------------------------------------------------
# cached build steps


def sha(*parts: object) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(p if isinstance(p, bytes) else str(p).encode())
        h.update(b"\0")
    return h.hexdigest()[:20]


class Builder:
    def __init__(self, a: argparse.Namespace):
        self.work = Path(a.work).resolve()
        self.oss = Path(a.oss_root).expanduser().resolve()
        self.jdk = Path(a.jdk).expanduser()
        self.a = a
        self.cache = self.work / "cache"
        self.cache.mkdir(parents=True, exist_ok=True)
        self.jdk_id = subprocess.run([self.jdk / "bin/java", "-version"], capture_output=True, text=True).stderr
        self.cpu = threading.Semaphore(a.jobs)
        self.locks: dict[str, threading.Lock] = collections.defaultdict(threading.Lock)
        self.guard = threading.Lock()
        self.digests: dict[Path, bytes] = {}

    def digest(self, p: Path) -> bytes:
        d = self.digests.get(p)
        if d is None:
            d = self.digests[p] = hashlib.sha256(p.read_bytes()).digest()
        return d

    def step(self, name: str, key: str, make: Callable[[Path], None]) -> Path:
        """cache/NAME-KEY, made by make(tmp dir) if it is not there."""
        out = self.cache / f"{name}-{key}"
        with self.guard:
            lock = self.locks[out.name]
        with lock:
            if not out.is_dir():
                tmp = Path(tempfile.mkdtemp(prefix=f".{name}-", dir=self.cache))
                try:
                    make(tmp)
                    tmp.rename(out)
                except BaseException:
                    shutil.rmtree(tmp, ignore_errors=True)
                    raise
        return out

    def javac(self, name: str, srcs: list[Path], flags: list[str], cp: list[Path], modular: bool = False,
              ap_cp: list[Path] = (), processors: list[str] = ()) -> Path:
        """A directory of classes."""
        key = sha(
            self.jdk_id, flags, modular, list(processors),
            *[x for a in ap_cp for x in (a.name, self.digest(a))],
            *[x for s in srcs for x in (s, self.digest(s))],
            *[x for c in cp for x in (c.name, self.digest(c))],
        )

        def make(tmp: Path) -> None:
            classes = tmp / "classes"
            classes.mkdir()
            if ap_cp or processors:
                gensrc = tmp / "gensrc"
                gensrc.mkdir()
                proc_args = ["-s", str(gensrc)]
                if ap_cp:
                    proc_args += ["-processorpath", os.pathsep.join(map(str, ap_cp))]
                if processors:
                    proc_args += ["-processor", ",".join(processors)]
            else:
                proc_args = ["-proc:none"]
            args = [*flags, *proc_args, "-nowarn", "-Xmaxerrs", "1000", "-encoding", "UTF-8", "-implicit:none", "-d", str(classes)]
            args += ["--module-path" if modular else "-cp", os.pathsep.join(map(str, cp))] if cp else ["-cp", str(tmp)]
            (tmp / "args").write_text("\n".join(quote_arg(x) for x in args + [str(s) for s in srcs]) + "\n")
            with self.cpu:
                try:
                    r = subprocess.run(
                        [self.jdk / "bin/javac", "-J-Xmx2g", f"@{tmp / 'args'}"],
                        capture_output=True, text=True, cwd=tmp, timeout=self.a.javac_timeout,
                    )
                except subprocess.TimeoutExpired as e:
                    raise Setup(f"javac timed out after {self.a.javac_timeout:.0f} s for {name}") from e
            if r.returncode != 0:
                log = self.work / f"javac-{name}.log"
                log.write_text(r.stderr + r.stdout)
                errs = [l for l in r.stderr.splitlines() if ": error:" in l]
                raise Setup(f"javac failed for {name}, {len(errs)} errors, see {log}: " + " | ".join(errs[:3]))

        return self.step(name, key, make) / "classes"

    def javac_jar(self, name: str, srcs: list[Path], flags: list[str], cp: list[Path], res: list[Path] = [],
                  modular: bool = False, module: str = "", ap_cp: list[Path] = (), processors: list[str] = ()) -> Path:
        """The same as a jar, with resources and, if `module` is set, an automatic module name."""
        classes = self.javac(name, srcs, flags, cp, modular, ap_cp=ap_cp, processors=processors)
        rs = [(f, f.relative_to(d)) for d in res for f in sorted(d.rglob("*")) if f.is_file()]

        def make(tmp: Path) -> None:
            fs = [(f, f.relative_to(classes)) for f in sorted(classes.rglob("*.class"))] + rs
            with zipfile.ZipFile(tmp / f"{name}.jar", "w") as z:
                if module:
                    z.writestr(zipfile.ZipInfo("META-INF/MANIFEST.MF", (2020, 1, 1, 0, 0, 0)), f"Manifest-Version: 1.0\r\nAutomatic-Module-Name: {module}\r\n\r\n")
                for f, rel in fs:
                    z.writestr(zipfile.ZipInfo(rel.as_posix(), (2020, 1, 1, 0, 0, 0)), f.read_bytes())

        return self.step(f"{name}-jar", sha(classes, module, *[x for f, r in rs for x in (r, self.digest(f))]), make) / f"{name}.jar"

    def templated(self, name: str, root: Path, subst: dict[str, str]) -> Path:
        files = sorted(root.rglob("*.java"))

        def make(tmp: Path) -> None:
            for f in files:
                t = f.read_text()
                for k, v in subst.items():
                    t = t.replace(k, v)
                o = tmp / f.relative_to(root)
                o.parent.mkdir(parents=True, exist_ok=True)
                o.write_text(t)

        return self.step(f"{name}-gen", sha(subst, *[x for f in files for x in (f, self.digest(f))]), make)

    def helpers(self, kind: str) -> tuple[Path, list[Path]]:
        """The Java side of this tool, compiled for one kind of launcher. Returns (classes, jars it needs)."""
        cp, names = {
            "junit4": (JUNIT4, ("OssTestRunner", "OssJUnit4")),
            "platform": (JUNIT5, ("OssTestRunner", "OssPlatform")),
            "jte": (tuple(f"gg.jte:{m}:3.2.5" for m in ("jte", "jte-runtime", "jte-extension-api")), ("GenJre", "JRE")),
        }[kind]
        return self.javac(f"helper-{kind}", [HELPERS / f"{n}.java" for n in names], [], jars(*cp)), jars(*cp)

    def jte(self, templates: Path, repo: Path, prefix: str = "", max_version: int = 0) -> Path:
        """junit-framework's generated JRE enum and tests."""
        classes, cp = self.helpers("jte")
        yaml = repo / "gradle/base/code-generator-model/src/main/resources/jre.yaml"
        lic = repo / "gradle/config/spotless/eclipse-public-license-2.0.java"
        files = sorted(templates.rglob("*.jte"))

        def make(tmp: Path) -> None:
            with tempfile.TemporaryDirectory(dir=self.work) as t:
                try:
                    r = subprocess.run(
                        [self.jdk / "bin/java", "-cp", os.pathsep.join(map(str, [classes, *cp])), "GenJre", templates, tmp, t, yaml, lic, prefix, str(max_version)],
                        capture_output=True, text=True, cwd=t, timeout=self.a.javac_timeout)
                except subprocess.TimeoutExpired as e:
                    raise Setup(f"template generation timed out after {self.a.javac_timeout:.0f} s for {templates}") from e
            if r.returncode != 0:
                raise Setup(f"template generation failed for {templates}: {r.stderr[-800:]}")

        return self.step("jte", sha(classes, prefix, max_version, *[x for f in [*files, yaml, lic] for x in (f, self.digest(f))]), make)


# ---------------------------------------------------------------------------------------------------------------------
# redeye


@dataclasses.dataclass
class Compiled:
    ok: bool
    tier: str
    ms: float
    detail: str
    classes: Optional[Path] = None

    @property
    def native(self) -> bool:
        return self.ok and self.tier in NATIVE_TIERS


def last_tier(output: str) -> tuple[str, str]:
    """The LAST tier line wins: a native attempt that is thrown away is followed by the fallback's line."""
    tier, reason = "?", ""
    for l in output.splitlines():
        m = re.search(r"\[redeye\] tier=(\w+)(.*)", l)
        if m:
            tier, reason = m.group(1), m.group(2).strip()
    return tier, reason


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


def redeye_compile(b: Builder, redeye: Path, t: Target, d: Path) -> Compiled:
    jar = d / "redeye.jar"
    if t.main_ap or t.main_processors:
        gensrc = d / "redeye-gensrc"
        gensrc.mkdir(parents=True, exist_ok=True)
        proc_args = ["-s", str(gensrc)]
        if t.main_ap:
            proc_args += ["-processorpath", os.pathsep.join(map(str, t.main_ap))]
        if t.main_processors:
            proc_args += ["-processor", ",".join(t.main_processors)]
    else:
        proc_args = ["-proc:none"]
    args = [*t.main_flags, *proc_args,
            *(["--module-path" if t.modular else "-cp", os.pathsep.join(map(str, t.main_cp))] if t.main_cp else []),
            "-nowarn", "--verbose",
            "--output", str(jar), "--output_header", str(d / "redeye-h.jar"), "--output_deps_proto", str(d / "redeye.jdeps"),
            f"--target_label=//oss:{t.name}", *map(str, t.main_srcs)]
    af = d / "redeye.args"
    af.write_text("\n".join(quote_arg(a) for a in args) + "\n")
    log = d / "redeye.log"
    env = {**os.environ, "JAVA_HOME": str(b.jdk)}
    with b.cpu, open(log, "wb") as err:
        p = subprocess.Popen(
            [str(redeye), "--persistent_worker"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err,
            env=env, cwd=d, start_new_session=True,
        )
        timed_out = []
        timer = threading.Timer(b.a.compile_timeout, lambda: (timed_out.append(1), kill_process_tree(p)))
        timer.start()
        LIVE.add(p)
        t0 = time.perf_counter()
        raw = None
        try:
            p.stdin.write(wp.write_delimited(wp.encode_work_request(wp.WorkRequest(arguments=[f"@{af}"], request_id=1))))
            p.stdin.flush()
            raw = wp.read_delimited_stream(p.stdout)
        except (OSError, EOFError, ValueError):
            pass
        ms = (time.perf_counter() - t0) * 1000
        try:
            p.stdin.close()
            p.wait(timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            kill_process_tree(p)
            p.wait()
        timer.cancel()
        LIVE.discard(p)
    errtext = log.read_text(errors="replace")
    if raw is None:
        why = f"no answer in {b.a.compile_timeout:.0f} s" if timed_out else f"the worker died (exit {p.returncode})"
        return Compiled(False, "?", ms, f"{why}: {errtext[-300:].strip()}")
    resp = wp.decode_work_response(raw)
    with open(log, "a") as f:
        f.write("\n--- response\n" + resp.output)
    tier, reason = last_tier(resp.output)
    if tier == "?":
        tier, reason = last_tier(errtext)
    if resp.exit_code != 0:
        return Compiled(False, tier, ms, f"exit {resp.exit_code}: {resp.output.strip()[:600]}")
    if not jar.is_file():
        return Compiled(False, tier, ms, "exit 0 but no jar")
    out = d / "redeye-classes"
    try:
        with zipfile.ZipFile(jar) as z:
            z.extractall(out)
    except (OSError, zipfile.BadZipFile) as e:
        return Compiled(False, tier, ms, f"bad jar: {e}")
    return Compiled(True, tier, ms, reason, out)


# ---------------------------------------------------------------------------------------------------------------------
# running tests


@dataclasses.dataclass
class Fail:
    chain: list[tuple[str, str, list[str]]]  # (class, message, frames), outermost first


@dataclasses.dataclass
class ClassRun:
    tests: dict[str, str] = dataclasses.field(default_factory=dict)  # id -> P F S(kipped) H(ang)
    fails: dict[str, Fail] = dataclasses.field(default_factory=dict)
    container: list[tuple[str, Fail]] = dataclasses.field(default_factory=list)
    done: bool = False


@dataclasses.dataclass
class Side:
    classes: dict[str, ClassRun]
    ms: float
    max_ms: int = 0  # the slowest single test
    notes: list[str] = dataclasses.field(default_factory=list)

    def count(self, k: str) -> int:
        return sum(1 for c in self.classes.values() for s in c.tests.values() if s in k)


ESC = re.compile(r"\\u([0-9a-f]{4})")


def unesc(s: str) -> str:
    if "\\" not in s:
        return s
    s = ESC.sub(lambda m: chr(int(m.group(1), 16)), s)
    # Java escapes UTF-16 units; join the surrogate pairs, or ids would differ from those that went through JSON.
    return s.encode("utf-16", "surrogatepass").decode("utf-16", "replace")


def parse_chain(s: str) -> Fail:
    out = []
    for t in unesc(s).split("\x1e"):
        p = t.split("\x1f")
        out.append((p[0], p[1] if len(p) > 1 else "", [f for f in p[2:] if f]))
    if out[-1][0].endswith("DiscoveryIssueException"):  # the platform only prints the real cause into its message
        for c in re.split(r"\n\s*(?:Cause|Caused by): ", out[-1][1])[1:]:
            m = re.match(r"([\w.$]+)(?:: (.*?))?(?=\n\tat |\Z)", c, re.S)
            if m:
                out.append((m.group(1), m.group(2) or "", [f"{a}:{b or -1}" for a, b in re.findall(r"\n\tat (?:[\w.@-]*/)*([\w.$<>]+)\((?:[^():]*)(?::(\d+))?\)", c)]))
    return Fail(out)


def parse_events(path: Path, into: Side) -> tuple[Optional[str], Optional[tuple[str, str]], bool]:
    """Reads one JVM's events. Returns (class it was in when it ended, hang (class, raw id), finished)."""
    cur: Optional[str] = None
    hang = None
    finished = False
    run = ClassRun()
    chains: dict[str, Fail] = {}
    if not path.is_file():
        return None, None, False
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if not line.endswith("\n"):
                break
            p = line[:-1].split("\t")
            k = p[0]
            if k == "P":
                run.tests[unesc(p[1])] = "P"
                into.max_ms = max(into.max_ms, int(p[2]))
            elif k == "I":
                run.tests[unesc(p[1])] = "S"
            elif k == "A":
                run.tests[unesc(p[1])] = "S"
                run.fails[unesc(p[1])] = chains[p[3]]
            elif k == "F":
                run.tests[unesc(p[1])] = "F"
                run.fails[unesc(p[1])] = chains[p[3]]
            elif k == "K":
                run.container.append((unesc(p[1]), chains[p[2]]))
            elif k == "T":
                chains[p[1]] = parse_chain(p[2])
            elif k == "C":
                cur = unesc(p[1])
                old = into.classes.get(cur)
                run = into.classes[cur] = ClassRun()
                if old:  # a second attempt, without the tests that hung
                    run.tests = {i: s for i, s in old.tests.items() if s == "H"}
                    run.fails = {i: old.fails[i] for i in run.tests if i in old.fails}
            elif k == "D":
                run.done = True
                cur = None
            elif k == "H":
                i = unesc(p[1])
                run.tests[i] = "H"
                run.fails[i] = Fail([("HANG", "no progress before the time limit", unesc(p[2]).split("\x1f"))])
                hang = (cur or "", p[1])
            elif k == "X" and cur:
                run.container.append((unesc(p[1]), Fail([("EXIT", "the JVM exited (System.exit or a signal) in this test", [])])))
            elif k == "Z":
                finished = True
    return cur, hang, finished


LIVE: set[subprocess.Popen] = set()


def kill_all(*_: object) -> None:
    """Test JVMs run in their own sessions, so Ctrl-C does not reach them."""
    for p in list(LIVE):
        kill_process_tree(p)
    if _:
        os._exit(130)


def clone(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    skip = shutil.ignore_patterns(".git", "target", "build", ".gradle", "node_modules")
    shutil.copytree(src, dst, ignore=skip, symlinks=True)


def run_side(b: Builder, t: Target, label: str, main: Path, tests: Path, names: list[str], hang: float, d: Path) -> Side:
    """Runs the test classes in t.shards JVMs, each in its own copy of the module directory."""
    side_dir = d / label
    shutil.rmtree(side_dir, ignore_errors=True)
    helper, launcher = b.helpers(t.mode)
    cp = [helper, main, *t.main_res, tests, *t.test_res, *t.main_cp, *t.test_cp]
    if t.mode == "platform" and not any("junit-platform-launcher" in str(c) for c in t.test_cp):
        cp += launcher
    cp = list(dict.fromkeys(cp))
    n = max(1, min(t.shards, len(names)))
    t0 = time.perf_counter()
    side_deadline = (time.monotonic() + b.a.side_timeout) if b.a.side_timeout > 0 else None

    def shard(i: int) -> Side:
        mine = names[i::n]
        sd = side_dir / f"s{i}"
        clone(t.cwd, sd / "cwd")
        (sd / "tmp").mkdir()
        (sd / "classes.txt").write_text("\n".join(mine) + "\n")
        (sd / "java.args").write_text("\n".join(quote_arg(x) for x in [
            "-Xverify:all", "-ea", "-Xmx1536m", "-Xss1m", "-XX:-OmitStackTraceInFastThrow", "-XX:+EnableDynamicAgentLoading",
            "-Djava.awt.headless=true", "-Duser.language=en", "-Duser.country=US", f"-Djava.io.tmpdir={sd / 'tmp'}",
            f"-XX:ErrorFile={sd / 'hs_err.log'}", *t.jvm, "-cp", os.pathsep.join(map(str, cp)), "OssTestRunner"]) + "\n")
        out = Side({}, 0)
        skips: list[tuple[str, str]] = []
        start = attempt = hangs = 0
        with b.cpu, open(sd / "out.log", "wb") as log:
            while start < len(mine):
                if side_deadline is not None and time.monotonic() >= side_deadline:
                    out.notes.append(f"side timed out after {b.a.side_timeout:.0f} s before completing {len(mine) - start} remaining test classes")
                    break
                (sd / "skips.txt").write_text("".join(f"{c}\t{i}\n" for c, i in skips))
                ev = sd / f"events-{attempt}.txt"
                attempt += 1
                limit = hang if hangs < 5 else min(hang, 10.0)
                p = subprocess.Popen(
                    [b.jdk / "bin/java", f"@{sd / 'java.args'}", "run", t.mode, sd / "classes.txt", ev, str(start), str(limit), sd / "skips.txt"],
                    stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, cwd=sd / "cwd", start_new_session=True)
                # The JVM's own watchdog reports hangs; this one is for a JVM that no longer runs Java code.
                LIVE.add(p)
                killed = False
                side_timed_out = False
                last, seen = time.monotonic(), -1
                while True:
                    try:
                        p.wait(timeout=2)
                        break
                    except subprocess.TimeoutExpired:
                        now = time.monotonic()
                        if side_deadline is not None and now >= side_deadline:
                            killed = True
                            side_timed_out = True
                            kill_process_tree(p)
                            continue
                        size = ev.stat().st_size if ev.exists() else 0
                        if size != seen:
                            last, seen = now, size
                        elif now - last > limit * 2 + 30:
                            killed = True
                            kill_process_tree(p)
                LIVE.discard(p)
                cur, hung, finished = parse_events(ev, out)
                if finished:
                    break
                if side_timed_out:
                    out.notes.append(f"side timed out after {b.a.side_timeout:.0f} s (killed shard {i} at {cur or '<startup>'})")
                    break
                if cur is None and not out.classes:
                    out.notes.append(f"the test JVM did not start (exit {p.returncode}), see {sd / 'out.log'}")
                    break
                if cur is None:  # died between two classes
                    start = 1 + max(mine.index(c) for c in out.classes)
                    continue
                at = mine.index(cur)
                if hung:
                    hangs += 1
                    again = (cur, hung[1]) in skips
                    tries = sum(1 for c, _ in skips if c == cur)
                    skips.append((cur, hung[1]))
                    start = at + 1 if again or tries >= 3 or hangs > 20 else at
                    if start == at + 1:
                        out.notes.append(f"{cur}: gave up on the rest of the class after {tries + 1} hangs")
                else:
                    why = "was killed: no output" if killed else f"died with exit code {p.returncode}"
                    run = out.classes[cur]
                    if not any(f.chain[0][0] == "EXIT" for _, f in run.container):
                        run.container.append(("<jvm>", Fail([("JVM", f"the JVM {why}", [])])))
                    start = at + 1
        return out

    with cf.ThreadPoolExecutor(n) as ex:
        parts = list(ex.map(shard, range(n)))
    side = Side({}, (time.perf_counter() - t0) * 1000)
    for x in parts:
        side.classes.update(x.classes)
        side.max_ms = max(side.max_ms, x.max_ms)
        side.notes += x.notes
    for ev in side_dir.glob("s*/events-*.txt"):  # guava has a million tests; the log is for the failures
        if ev.stat().st_size > 5_000_000:
            with open(ev, encoding="utf-8", errors="replace") as f, open(ev.with_suffix(".tmp"), "w", encoding="utf-8") as o:
                o.writelines(l for l in f if not l.startswith("P\t"))
            ev.with_suffix(".tmp").replace(ev)
    for s in side_dir.glob("s*"):
        shutil.rmtree(s / "cwd", ignore_errors=True)
        shutil.rmtree(s / "tmp", ignore_errors=True)
    return side


def side_json(s: Side) -> dict:
    return {"ms": s.ms, "max_ms": s.max_ms, "notes": s.notes, "classes": {
        n: {"tests": c.tests, "fails": {i: f.chain for i, f in c.fails.items()},
            "container": [[i, f.chain] for i, f in c.container], "done": c.done} for n, c in s.classes.items()}}


def side_from(j: dict) -> Side:
    def fail(ch: list) -> Fail:
        return Fail([(c, m, f) for c, m, f in ch])
    return Side({n: ClassRun(c["tests"], {i: fail(f) for i, f in c["fails"].items()}, [(i, fail(f)) for i, f in c["container"]], c["done"])
                 for n, c in j["classes"].items()}, j["ms"], j["max_ms"], j["notes"])


# ---------------------------------------------------------------------------------------------------------------------
# root causes


def top(cls: str) -> str:
    return cls.split("$", 1)[0]


class Causes:
    """Turns a failure into (signature, where): equal signatures are one root cause."""

    def __init__(self, main: Path, tests: Path):
        self.main = self.tops(main)
        self.tests = self.tops(tests)

    @staticmethod
    def tops(d: Path) -> set[str]:
        return {top(f.relative_to(d).as_posix()[:-6].replace("/", ".")) for f in d.rglob("*.class")}

    def frame(self, frames: list[str]) -> str:
        for known in (self.main, self.tests):
            for f in frames:
                if top(f.rsplit(".", 1)[0]) in known:
                    return f
        return ""

    # Linkage errors whose message names the culprit: whoever triggers one is not part of the cause.
    NAMED = ("ClassFormatError", "NoSuchMethodError", "NoSuchFieldError", "NoClassDefFoundError", "IllegalAccessError",
             "IncompatibleClassChangeError", "AbstractMethodError", "UnsupportedClassVersionError")

    def __call__(self, f: Fail) -> tuple[str, str]:
        chain = f.chain
        # The deepest linkage error explains everything around it; otherwise the deepest cause does.
        pick = chain[-1]
        for c in chain:
            if c[0].startswith("java.lang.") and c[0].endswith("Error") and c[0] not in ("java.lang.AssertionError", "java.lang.ExceptionInInitializerError"):
                pick = c
        cls, msg, frames = pick
        # "Could not initialize class X", caused by "ExceptionInInitializerError: Exception java.lang.VerifyError: ... [in thread "main"]"
        for c in reversed(chain):
            m = re.match(r'Exception ([\w.$]+): (.*) \[in thread ".*"\]$', c[1] or "", re.S)
            if c[0] == "java.lang.ExceptionInInitializerError" and m:
                cls, msg, frames = m.group(1), m.group(2), c[2] or frames
                break
        where = self.frame(frames) or next((w for w in (self.frame(c[2]) for c in reversed(chain)) if w), "")
        short = cls.rsplit(".", 1)[-1]
        loc = re.search(r"Location:\s*(\S+)", msg)
        if loc:  # VerifyError and friends: the method that does not verify is the cause, whoever loaded it
            why = re.search(r"Reason:\s*(.*)", msg)
            line = re.sub(r"\(.*", "", msg.split("\n")[0]).strip()
            return f"{short}: {line}{' - ' + why.group(1).strip() if why else ''}", loc.group(1).split("(")[0].replace("/", ".") + "".join(loc.group(1).partition("(")[1:])
        line = next((l.strip() for l in msg.split("\n") if l.strip()), "")
        if cls in ("HANG", "JVM", "EXIT"):
            return f"{cls}: {line}", where
        if isinstance(line, str) and ("Assert" in cls or "Comparison" in cls or "Truth" in cls):
            line = re.sub(r"<.*?>|\[.*\]|\".*?\"|'.*?'", "_", line)
            line = re.sub(r"\d+", "N", line)
        return f"{short}: {line[:200]}", where


@dataclasses.dataclass
class Group:
    """Tests that one root cause breaks."""
    cause: str
    at: str
    exception: str  # as the first of the tests saw it
    message: str
    stack: list[str]
    count: int = 0
    tests: list[str] = dataclasses.field(default_factory=list)  # the first MAX of them

    MAX = 500


@dataclasses.dataclass
class Row:
    name: str
    error: str = ""
    ref: Optional[Side] = None
    ref_cached: bool = False
    new: Optional[Side] = None
    comp: Optional[Compiled] = None
    flaky: set[tuple[str, str]] = dataclasses.field(default_factory=set)
    broken: collections.Counter = dataclasses.field(default_factory=collections.Counter)  # not run/failed/hung/skipped -> tests
    groups: list[Group] = dataclasses.field(default_factory=list)
    only_new: int = 0  # passes on redeye's classes, not on javac's
    identical: str = ""
    missing: list[str] = dataclasses.field(default_factory=list)

    @property
    def regressions(self) -> int:
        return sum(self.broken.values())

    excluded: list[tuple[str, str]] = dataclasses.field(default_factory=list)


def compare(row: Row, causes: Causes) -> None:
    ref, new = row.ref, row.new
    groups: dict[tuple[str, str], Group] = {}
    seen: dict[int, Group] = {}  # failures are shared objects, see OssTestRunner.ref
    keep: list[Fail] = []  # so that ids stay unique
    for cn, rc in ref.classes.items():
        nc = new.classes.get(cn, ClassRun())
        fallback = None
        for tid, st in rc.tests.items():
            now = nc.tests.get(tid)
            if (cn, tid) in row.flaky:
                continue
            if st != "P":
                row.only_new += st in "FH" and now == "P"
                continue
            if now == "P":
                continue
            if now is None:  # never ran: the class or the JVM failed first
                if fallback is None:  # a class-level failure, reported as such or as JUnit 4's "initializationError"
                    fallback = nc.container[0][1] if nc.container else next(
                        (f for i, f in nc.fails.items() if nc.tests.get(i) in ("F", "H") and (i not in rc.tests or not nc.done)), None)
                f = fallback or Fail([("NOTRUN", "the test did not run" if nc.tests else "the class did not run", [])])
            elif now == "S":
                f = nc.fails.get(tid) or Fail([("SKIPPED", "skipped with redeye's classes", [])])
            else:
                f = nc.fails[tid]
            g = seen.get(id(f))
            if g is None:
                sig, where = causes(f)
                named = sig.split(":", 1)[0] in Causes.NAMED
                k = (sig, "" if named else re.sub(r":-?\d+$", "", where))
                g = groups.get(k)
                if g is None:
                    c, m, fr = f.chain[0]
                    g = groups[k] = Group(sig, where, c, m[:3000], fr)
                g.at = g.at or where
                seen[id(f)] = g
                keep.append(f)
            g.count += 1
            if g.count <= Group.MAX:
                g.tests.append(f"{cn} {tid}")
            row.broken[{None: "not run", "F": "failed", "H": "hung", "S": "skipped"}[now]] += 1
    row.groups = sorted(groups.values(), key=lambda g: -g.count)


# ---------------------------------------------------------------------------------------------------------------------
# one repo


def class_names(d: Path) -> list[str]:
    return sorted(f.relative_to(d).as_posix()[:-6].replace("/", ".") for f in d.rglob("*.class") if f.name != "module-info.class")


def check_no_double(t: Target, main: Path) -> None:
    """A dependency that carries the classes under test would hide what redeye left out."""
    mine = {f.relative_to(main).as_posix() for f in main.rglob("*.class")} - {"module-info.class"}
    for c in [*t.main_cp, *t.test_cp]:
        with zipfile.ZipFile(c) as z:
            both = mine.intersection(z.namelist())
        if both:
            raise Setup(f"{c} also has {len(both)} classes under test, such as {sorted(both)[0]}")


def do_repo(b: Builder, name: str, redeye: Optional[Path]) -> Row:
    row = Row(name)
    d = b.work / "runs" / name
    d.mkdir(parents=True, exist_ok=True)
    try:
        t = TARGETS[name](b)
        row.excluded = t.excluded
        if b.a.no_parameters:
            t.main_flags = [f for f in t.main_flags if f != "-parameters"]
        main = b.javac(f"{name}-main", t.main_srcs, t.main_flags, t.main_cp, t.modular,
                       ap_cp=t.main_ap, processors=t.main_processors)
        check_no_double(t, main)
        # Tests see the reference classes as a jar, like any other dependency.
        main_jar = b.javac_jar(f"{name}-main", t.main_srcs, t.main_flags, t.main_cp, modular=t.modular,
                               ap_cp=t.main_ap, processors=t.main_processors)
        tests = b.javac(f"{name}-test", t.test_srcs, ["-g", *t.test_flags], [main_jar, *t.main_cp, *t.test_cp],
                        ap_cp=t.test_ap, processors=t.test_processors)

        inc, exc = re.compile(t.include), re.compile(t.exclude)
        cands = [n for n in class_names(tests) if inc.fullmatch(n) and not exc.fullmatch(n)]
        helper, launcher = b.helpers(t.mode)

        def find(tmp: Path) -> None:
            (tmp / "in").write_text("\n".join(cands) + "\n")
            cp = os.pathsep.join(map(str, [helper, main, tests, *t.main_cp, *t.test_cp, *launcher]))
            (tmp / "java.args").write_text(
                "\n".join(quote_arg(x) for x in ["-cp", cp, "OssTestRunner"]) + "\n",
                encoding="utf-8",
            )
            try:
                r = subprocess.run([b.jdk / "bin/java", f"@{tmp / 'java.args'}", "discover", t.mode, tmp / "in", tmp / "out"],
                                   capture_output=True, text=True, timeout=b.a.javac_timeout)
            except subprocess.TimeoutExpired as e:
                raise Setup(f"test discovery timed out after {b.a.javac_timeout:.0f} s") from e
            if r.returncode != 0 or r.stderr.strip():
                raise Setup(f"test discovery failed: {r.stderr[-600:]}")

        names = (b.step(f"{name}-names", sha(helper, main, tests, cands), find) / "out").read_text().split()
        if b.a.tests:
            names = [n for n in names if re.search(b.a.tests, n)]
        if not names:
            raise Setup("no test classes")

        ref_hang = t.ref_hang if t.ref_hang is not None else b.a.ref_hang
        key = sha(b.jdk_id, main, tests, names, t.jvm, t.shards, t.mode, helper, b.a.ref_runs,
                  *[x for r in [*t.main_res, *t.test_res] for f in sorted(r.rglob("*")) if f.is_file() for x in (f, b.digest(f))])
        rf = b.cache / f"{name}-ref-{key}.json.gz"
        if rf.is_file() and not b.a.fresh_ref:
            j = json.loads(gzip.decompress(rf.read_bytes()))
            row.ref, row.flaky, row.ref_cached = side_from(j["side"]), {tuple(x) for x in j["flaky"]}, True
        else:
            row.ref = run_side(b, t, "ref", main, tests, names, ref_hang, d)
            for k in range(1, b.a.ref_runs):
                other = run_side(b, t, f"ref{k + 1}", main, tests, names, ref_hang, d)
                for cn in names:
                    x, y = (s.classes.get(cn, ClassRun()).tests for s in (row.ref, other))
                    row.flaky |= {(cn, i) for i in x.keys() | y.keys() if x.get(i) != y.get(i)}
            if not row.ref.notes:
                data = json.dumps({"side": side_json(row.ref), "flaky": sorted(row.flaky)}).encode()
                tmp = rf.with_suffix(".tmp")
                tmp.write_bytes(gzip.compress(data, 1))
                tmp.replace(rf)
        if b.a.ref_only:
            return row

        if b.a.control:
            row.comp = Compiled(True, "control", 0, "javac's own classes", main)
        else:
            for old in ("redeye-classes", "redeye.jar"):
                shutil.rmtree(d / old, ignore_errors=True) if (d / old).is_dir() else (d / old).unlink(missing_ok=True)
            row.comp = redeye_compile(b, redeye, t, d)
        if not row.comp.ok:
            return row
        want = {n: main / (n.replace(".", "/") + ".class") for n in class_names(main)}
        got = set(class_names(row.comp.classes))
        row.missing = sorted(set(want) - got)
        same = sum(1 for n, p in want.items() if n in got and p.read_bytes() == (row.comp.classes / p.relative_to(main)).read_bytes())
        row.identical = f"{same}/{len(want)}"
        if b.a.skip_fallback and not b.a.control and not row.comp.native:
            return row
        hang = max(b.a.hang, 3 * row.ref.max_ms / 1000)
        row.new = run_side(b, t, "redeye", row.comp.classes, tests, names, hang, d)
        compare(row, Causes(main, tests))
        return row
    except Setup as e:
        row.error = str(e)
    except Exception as e:  # one broken repo must not end the run
        row.error = f"harness error: {type(e).__name__}: {e}"
        import traceback
        (d / "harness-error.log").write_text(traceback.format_exc())
    return row


# ---------------------------------------------------------------------------------------------------------------------
# report


def nums(s: Optional[Side]) -> str:
    if s is None:
        return f"{'-':>8} {'-':>8} {'-':>7} {'-':>7}"
    return f"{s.count('PFSH'):>8} {s.count('P'):>8} {s.count('FH'):>7} {s.count('S'):>7}"


def verdict(r: Row, a: argparse.Namespace) -> str:
    if r.error:
        return "SETUP ERROR"
    if r.comp is None:
        return "reference only"
    if not r.comp.ok:
        return "COMPILE FAILED"
    if a.control:
        return "control " + ("ok" if not r.regressions else "BROKEN")
    if not r.comp.native:
        return "FALLBACK (javac's classes)" + (f", {r.regressions} regressions" if r.regressions else "")
    return "PASS" if not r.regressions else f"{r.regressions} REGRESSIONS"


def report(rows: list[Row], a: argparse.Namespace, work: Path) -> None:
    for r in rows:
        print(f"\n=== {r.name}: {verdict(r, a)}")
        if r.error:
            print(f"  {r.error}")
        for what, why in r.excluded:
            print(f"  excluded: {what}: {why}")
        if r.ref:
            bad = [(c, i, x.fails[i]) for c, x in r.ref.classes.items() for i, s in x.tests.items() if s in "FH"]
            cont = [(c, i, f) for c, x in r.ref.classes.items() for i, f in x.container]
            if bad or cont:
                print(f"  baseline failures (javac's classes fail too, not counted): {len(bad)} tests, {len(cont)} classes/containers")
                for c, i, f in (bad + cont)[: a.max_groups]:
                    print(f"    {c} {i[:100]}: {f.chain[-1][0]}: {' '.join(f.chain[-1][1].split())[:140]}")
            if r.flaky:
                print(f"  flaky (differs between javac runs, not counted): {len(r.flaky)}: " + ", ".join(f"{c.rsplit('.', 1)[-1]} {i[:60]}" for c, i in sorted(r.flaky)[:5]))
            for n in r.ref.notes:
                print(f"  reference note: {n}")
        if r.comp:
            print(f"  redeye: tier={r.comp.tier} {r.comp.ms:.0f} ms {' '.join(r.comp.detail.split())[:400]}")
        if r.identical:
            print(f"  classes byte-identical to javac's: {r.identical}" + (f"; missing {len(r.missing)}: {', '.join(r.missing[:4])}" if r.missing else ""))
        if r.new:
            for n in r.new.notes[:5]:
                print(f"  redeye note: {n}")
            if r.only_new:
                print(f"  {r.only_new} tests pass only with redeye's classes")
        if r.regressions:
            print(f"  {r.regressions} regressions ({', '.join(f'{n} {k}' for k, n in r.broken.most_common())}) from {len(r.groups)} root causes:")
            for g in r.groups[: a.max_groups]:
                print(f"  {g.count:>7}  {g.cause}\n           at {g.at or '?'}\n           e.g. {g.tests[0][:160]}")
                if g.exception.rsplit(".", 1)[-1] != g.cause.split(":", 1)[0]:
                    print(f"           seen as {g.exception}: {' '.join(g.message.split())[:150]}")
            if len(r.groups) > a.max_groups:
                print(f"           ... {len(r.groups) - a.max_groups} more causes in {work / 'runs' / r.name / 'result.json'}")

    print()
    print(f"{'':<23}|{'javac':^34}|{'redeye':^34}|")
    print(f"{'repo':<23}|{'found':>8} {'passed':>8} {'failed':>7} {'skipped':>7} |{'found':>8} {'passed':>8} {'failed':>7} {'skipped':>7} | {'tier':<8} verdict")
    for r in rows:
        print(f"{r.name:<23}|{nums(r.ref)} |{nums(r.new)} | {r.comp.tier if r.comp else '-':<8} {verdict(r, a)}")


class _CheckBuilder:
    """Lightweight Builder stand-in for --check-deps (never invokes javac or writes caches)."""

    def __init__(self, oss: Path):
        self.oss = oss

    def javac_jar(self, name: str, *_a: object, **_kw: object) -> Path:
        return Path(f"<built:{name}.jar>")

    def templated(self, name: str, root: Path, _subst: dict[str, str]) -> Path:
        return root

    def jte(self, templates: Path, *_a: object, **_kw: object) -> Path:
        return templates

    def step(self, name: str, *_a: object, **_kw: object) -> Path:
        return Path(f"<step:{name}>")

    def digest(self, _p: Path) -> bytes:
        return b""


def check_deps(oss: Path, names: list[str]) -> int:
    """Audit repo checkout availability and cached JAR coordinates without running builds."""
    global FETCH_MISSING
    prev = FETCH_MISSING
    FETCH_MISSING = False
    cb = _CheckBuilder(oss)
    print(f"oss-root: {oss}")
    print(f"jar-roots: {', '.join(str(r) for r in JAR_ROOTS)}")
    print(f"gradle-root: {GRADLE_ROOT}")
    print(f"maven-mirror: {MAVEN_MIRROR}")
    print(f"detected-jdk: {detect_jdk()}\n")
    ok = 0
    bad = 0
    # Intercept find_jar so we report ALL missing JARs per target, not just the first one.
    orig_find = globals()["find_jar"]
    for name in names:
        missing: list[str] = []

        def probe(coord: str, _orig=orig_find, _miss=missing) -> Path:
            try:
                return _orig(coord)
            except Setup:
                _miss.append(coord)
                return Path(f"<missing:{coord}>")

        globals()["find_jar"] = probe
        err = ""
        try:
            t = TARGETS[name](cb)  # type: ignore[arg-type]
            extra = f" [AP: {','.join(t.main_processors)}]" if t.main_processors else ""
        except Setup as e:
            err = str(e)
            extra = ""
        finally:
            globals()["find_jar"] = orig_find
        if err:
            print(f"MISS {name:<23} {err}")
            bad += 1
        elif missing:
            uniq = sorted(set(missing))
            print(f"DEPS {name:<23} missing {len(uniq)} jar(s): {', '.join(uniq[:6])}" + (f" ... (+{len(uniq) - 6})" if len(uniq) > 6 else ""))
            bad += 1
        else:
            print(f"OK   {name:<23} ready{extra}")
            ok += 1
    FETCH_MISSING = prev
    print(f"\n{ok} ready, {bad} missing checkout/deps out of {len(names)}")
    return 1 if bad else 0


def main() -> int:
    global JAR_ROOTS, MAVEN_MIRROR, FETCH_MISSING
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--redeye", default=str(default_redeye_bin()), help="binary to test (or $REDEYE_BIN); copied first so it may be rebuilt meanwhile")
    ap.add_argument("--oss-root", default=str(default_oss_root()), help="directory of OSS repo checkouts (or $REDEYE_OSS_ROOT / $REDEYE_WORK/repos)")
    ap.add_argument("--jdk", default=str(detect_jdk()), help="JDK home (defaults to $JAVA_HOME or auto-detected JDK 24 / newest installed)")
    ap.add_argument("--allow-any-jdk", action="store_true", help="allow non-JDK-24 installations (e.g. JDK 21 or 25) for smoke checks")
    ap.add_argument("--work", default=str(Path(tempfile.gettempdir()) / "redeye-oss-junit"), help="cache, logs and results")
    ap.add_argument("--settings", type=Path, default=None, help="Maven settings.xml path (defaults to $MAVEN_USER_HOME/settings.xml or ~/.m2/settings.xml)")
    ap.add_argument("--maven-mirror", default=None, help=f"Maven mirror base URL for --fetch-missing (defaults to settings.xml mirror, $MAVEN_BASE, or {DEFAULT_MAVEN_BASE})")
    ap.add_argument("--fetch-missing", action="store_true", help="download missing JARs from the configured Maven mirror into local repository (offline by default)")
    ap.add_argument("--check-deps", action="store_true", help="audit repo checkouts and cached JARs without compiling or running tests")
    ap.add_argument("--only", nargs="*", metavar="REPO")
    ap.add_argument("--tests", metavar="REGEX", help="only the test classes whose name matches")
    ap.add_argument("--ref-only", action="store_true")
    ap.add_argument("--control", action="store_true", help="javac's classes on both sides: a check of the harness itself")
    ap.add_argument("--skip-fallback", action="store_true", help="do not run the tests when redeye fell back to javac's own classes")
    ap.add_argument("--no-parameters", action="store_true", help="leave out -parameters, which the builds of guava and junit pass and redeye answers with a fallback")
    ap.add_argument("--fresh-ref", action="store_true", help="run the reference side again even if its results are cached")
    ap.add_argument("--ref-runs", type=int, default=2, help="reference runs on a cache miss; tests that differ are flaky")
    ap.add_argument("--hang", type=float, default=30, help="seconds for one test on redeye's classes (at least 3x the slowest reference test)")
    ap.add_argument("--ref-hang", type=float, default=300)
    ap.add_argument("--javac-timeout", type=float, default=300, help="seconds before killing javac/discovery/template subprocesses")
    ap.add_argument("--side-timeout", type=float, default=1200, help="wall-clock seconds budget per test side (0 disables; guards against slow suites like commons-io)")
    ap.add_argument("--compile-timeout", type=float, default=300)
    ap.add_argument("--jobs", type=int, default=max(2, (os.cpu_count() or 4) // 2), help="JVMs at a time")
    ap.add_argument("--max-groups", type=int, default=12, help="root causes shown for each repo")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.settings is not None:
        lr, _ = parse_m2_settings(a.settings)
        if lr is not None and lr not in JAR_ROOTS:
            JAR_ROOTS = [lr, *JAR_ROOTS]
    MAVEN_MIRROR = (a.maven_mirror if a.maven_mirror.endswith("/") else a.maven_mirror + "/") if a.maven_mirror else resolve_maven_mirror(a.settings)
    FETCH_MISSING = a.fetch_missing
    if a.list:
        print("\n".join(TARGETS))
        return 0
    names = a.only or list(TARGETS)
    unknown = [n for n in names if n not in TARGETS]
    if unknown:
        print(f"unknown repos {unknown}; known: {', '.join(TARGETS)}", file=sys.stderr)
        return 2
    if a.check_deps:
        return check_deps(Path(a.oss_root).expanduser().resolve(), names)
    signal.signal(signal.SIGINT, kill_all)
    signal.signal(signal.SIGTERM, kill_all)
    b = Builder(a)
    if '"24' not in b.jdk_id and not a.allow_any_jdk:
        print(f"--jdk must be a JDK 24 (pass --allow-any-jdk to override): {b.jdk_id.strip()}", file=sys.stderr)
        return 2
    redeye = None
    if not (a.ref_only or a.control):
        src = Path(a.redeye)
        if not src.is_file():
            print(f"no redeye binary at {src}", file=sys.stderr)
            return 2
        data = src.read_bytes()
        redeye = b.work / "bin" / f"redeye-{hashlib.sha256(data).hexdigest()[:12]}"
        if not redeye.is_file():
            redeye.parent.mkdir(exist_ok=True)
            shutil.copy2(src, redeye)
        print(f"redeye {redeye.name[7:]} from {src}")
    t0 = time.perf_counter()
    rows: dict[str, Row] = {}
    with cf.ThreadPoolExecutor(max(1, min(4, a.jobs))) as ex:
        futs = {ex.submit(do_repo, b, n, redeye): n for n in names}
        for f in cf.as_completed(futs):
            r = rows[futs[f]] = f.result()
            print(f"[{time.perf_counter() - t0:6.1f} s] {r.name}: {verdict(r, a)}", file=sys.stderr, flush=True)
            res = {"repo": r.name, "verdict": verdict(r, a), "error": r.error, "excluded": r.excluded, "missing_classes": r.missing,
                   "identical": r.identical, "tier": r.comp.tier if r.comp else None, "detail": r.comp.detail if r.comp else None,
                   "flaky": sorted(r.flaky), "regressions": r.regressions, "broken": r.broken,
                   "causes": [dataclasses.asdict(g) for g in r.groups],
                   **{k: s and {"found": s.count("PFSH"), "passed": s.count("P"), "failed": s.count("FH"), "skipped": s.count("S")}
                      for k, s in (("javac", r.ref), ("redeye", r.new))}}
            (b.work / "runs" / r.name / "result.json").write_text(json.dumps(res, indent=1))
    ordered = [rows[n] for n in names]
    report(ordered, a, b.work)
    print(f"\n{time.perf_counter() - t0:.0f} s; logs and full results: {b.work / 'runs'}")
    bad = any(r.error or r.regressions or (r.comp and not (r.comp.native or (a.control and r.comp.ok))) for r in ordered)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
