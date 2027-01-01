# Lombok Pins Status (3B Audit)

Audit of local Maven/Gradle caches against `LOMBOKS` in `cli/typed.blood:242-312` on `stage/wave2-ultra` (`f0fae6c`).

## Digest Algorithm Note

`cli/typed.blood` pins Lombok JARs by **BLAKE3**, not SHA-256:

- `cli/typed.blood:242-243`: `const LOMBOKS: [str; 5]` (BLAKE3 digests for `1.18.34`, `1.18.36`, `1.18.38`, `1.18.42`, `1.18.48`).
- `cli/typed.blood:300-301`: `let sum = hex32(std.hash.blake3(raw.view_of()))` matched linearly against `LOMBOKS`.
- `cli/lombok_edge_tests.blood:315-339`: asserts `LOMBOKS` has 5 unique lowercase 64-hex entries, accepts the 5 pinned digests, and rejects `1.18.30`, `1.18.32`, and malformed/unknown digests.

`b3sum` and Python `blake3` are not installed in this environment, so BLAKE3 values below are quoted from `cli/typed.blood` and `docs/lombok-coverage.md` (not re-computed here), while SHA-256 digests were computed directly with `sha256sum`.

## Local Cache Inventory

Read-only scan of `~/.m2` and `~/.gradle` (no downloads, no network, no `javac`):

- `~/.gradle`: directory exists, 0 Lombok artifacts found.
- `~/.m2/repository/org/projectlombok/lombok/`: 6 versions found (`1.18.30`, `1.18.32`, `1.18.34`, `1.18.36`, `1.18.42`, `1.18.48`).
- `~/.m2/repository/com/android/tools/external/lombok/lombok-ast/`: `0.2.1` and `0.2.3` exist; unrelated parser library (not matched by `lombok.launch.AnnotationProcessorHider$$` in `cli/typed.blood:297`).
- Not cached locally: `1.18.38` (already pinned in `LOMBOKS`), plus older corpus versions mentioned in `docs/lombok-coverage.md` (`1.16.14`, `1.18.4`, `1.18.12`, `1.18.22`).

| Version | Local JAR (under `~/.m2/repository/org/projectlombok/lombok/`) | SHA-256 (`sha256sum`) | BLAKE3 (from repo docs / `cli/typed.blood`) | In `cli/typed.blood` `LOMBOKS`? | Current Status |
|---|---|---|---|---|---|
| `1.18.30` | `1.18.30/lombok-1.18.30.jar` | `14151b47582d570b4de16a147ece3bdbd19ace4aee5bde3a5578c87db9ecb998` | `4b19cf7e118d4bf4d9a8028c740a724ff493714505acdf3a4fd10f5cf532b8a8` | No (explicitly rejected in `cli/lombok_edge_tests.blood:333`) | Excluded: defaults `addLombokGeneratedAnnotation = false` and `@SneakyThrows` emits `lombok.Lombok.sneakyThrow` |
| `1.18.32` | `1.18.32/lombok-1.18.32.jar` | `97574674e2a25f567a313736ace00df8787d443de316407d57fc877d9f19a65d` | `01921c69913f892f22a17d0160919a88da6f0a984c0aa99cf420a9f8f6f4cb59` | No (explicitly rejected in `cli/lombok_edge_tests.blood:334`) | Excluded: defaults `addLombokGeneratedAnnotation = false` |
| `1.18.34` | `1.18.34/lombok-1.18.34.jar` | `c27d6b2aff56241d1b07fcbcc6b183709e6b432c80f7374eeb1d823e86d4b81a` | `efa733af44e0112aac63c41aee799340a70505030be77adcdee74f795cd385a4` | Yes (`LOMBOKS[0]`) | Pinned (JDK 21 black-box verified per `docs/lombok-coverage.md:49-51`) |
| `1.18.36` | `1.18.36/lombok-1.18.36.jar` | `73b6b05b6a2d365b700bab08d30f94de9d336490bc0acce5b6181fef48cbf18e` | `6a9f0945d973adedc4c79d1451ae95ab6d28ad67db228f5106e97d9a90785fa7` | Yes (`LOMBOKS[1]`) | Pinned (JDK 21 black-box verified per `docs/lombok-coverage.md:49-52`) |
| `1.18.38` | *(not present in `~/.m2` or `~/.gradle`)* | *(n/a — not cached)* | `b5424f3a0db86b8a3be183b955193a05423bd3bf0df6def25f2b1488750f7213` | Yes (`LOMBOKS[2]`) | Pinned (original baseline; not re-run locally in `docs/lombok-coverage.md:50`) |
| `1.18.42` | `1.18.42/lombok-1.18.42.jar` | `3488a4e9994c26596baaceebee58cad36a50e3bdaec5be72b5834d3c3b560306` | `1d1f2bac1652dc073e2800d1f10fc231918517d9db13dde9f52f2a1cd40665ec` | Yes (`LOMBOKS[3]`) | Pinned (JDK 21 & JDK 25 `--release 21` noted in `docs/lombok-coverage.md:53,58`) |
| `1.18.48` | `1.18.48/lombok-1.18.48.jar` | `85477a4655ebb2c074a9099cfb749be454449fee564d4282610df1b85f7c508b` | `209eb298f2f6fd6f78255bd7b378376e5c9f0f45a1f6661528c9d7d353e097eb` | Yes (`LOMBOKS[4]`) | Pinned (JDK 21 & JDK 25 `--release 21` noted in `docs/lombok-coverage.md:54,58`) |

> Note: Earlier sections of `docs/lombok-coverage.md` (lines 22, 38, 66) and `docs/ap-gating-audit.md` (line 40) still describe the pre-`fix/3b1-lombok-fixes` 1-entry allowlist (`1.18.38` only). `cli/typed.blood:242-243` already contains all 5 pins above.

## Black-Box Verification Matrix (Before Adding Any New Version to `LOMBOKS`)

Do not add a Lombok JAR digest to `cli/typed.blood` `LOMBOKS` (which gates `unlombok` + `cli/sneaky.blood` byte-equality) until all checks below pass via black-box `javac` + `javap -p -v` (or class-file byte diff) against a currently pinned reference (`1.18.36` / `1.18.42` / `1.18.48`), without consulting JDK source:

| Check | Config / Flags | What Must Match | Known Failure Modes (from `1.18.30` / `1.18.32`) |
|---|---|---|---|
| 1. `lombok.addLombokGeneratedAnnotation` default | No `lombok.config` present | Generated members carry `@lombok.Generated` by default (matching `unlombok` and `1.18.34+`). | `1.18.30` and `1.18.32` default to `false` (all 20 probe classes differ unless overridden). |
| 2. `lombok.addLombokGeneratedAnnotation = true` | `lombok.config` with `lombok.addLombokGeneratedAnnotation = true` | Byte-for-byte / `javap -p -v` match with default run and `plain_config` (`cli/typed.blood:329-336`). | Note `plain_config` rejects `= false` and `= TRUE`; version-specific defaults would require gating in `cli/typed.blood` rather than blind `LOMBOKS` inclusion. |
| 3. `lombok.addLombokGeneratedAnnotation = false` (negative) | `lombok.config` with `lombok.addLombokGeneratedAnnotation = false` | Confirms `plain_config` returns `false` and hands compilation to `javac`. | N/A (policy guard tested in `cli/lombok_edge_tests.blood:348`). |
| 4. `@SneakyThrows` post-compiler `sneakyThrow` rewrite | Default (`-Dlombok.disablePostCompiler` unset) | Final `.class` eliminates `lombok/Lombok.sneakyThrow` calls and matches `cli/sneaky.blood` constant-pool / bytecode rewrite rules (including `try`/catch, multiple exception types, non-empty bodies, and `@NonNull` + `@SneakyThrows`). | `1.18.30` still emits `lombok.Lombok.sneakyThrow` even when `addLombokGeneratedAnnotation = true`. |
| 5. `@SneakyThrows` pre-post-compiler probe | `-Dlombok.disablePostCompiler=true` | Confirms `lombok/Lombok.sneakyThrow` call shape matches what `cli/lombok.blood:1521` emits and `cli/sneaky.blood:65` detects (`lombok/Lombok` + `sneakyThrow`). | Verify no renamed helper/descriptor or new invoke pattern. |
| 6. Core annotation output parity | Default config, JDK 21 (and `--release 21` on target JDKs e.g. JDK 25) | Zero diffs vs reference across `@Getter` (incl. `lazy = true`), `@Setter`, `@Data`, `@Value`, `@Builder` (incl. `.Default`, `@Singular`, `toBuilder`), `@AllArgsConstructor`, `@NoArgsConstructor` (incl. `force`, `staticName`), `@RequiredArgsConstructor`, `@EqualsAndHashCode`, `@ToString`, `@Slf4j`, `@With`, `@Wither` (incl. class `@Wither` + field `@Wither(AccessLevel.NONE)` quirk), `@UtilityClass`, `@FieldDefaults`, `@Accessors`, `@Synchronized`, `@Cleanup`, `@NonNull`. | `1.18.34`/`1.18.36` hit JDK 25 internal errors (`rc=3`) on JDK 25 `--release 21` (see `docs/lombok-coverage.md:58`); record supported JDK matrix explicitly. |
| 7. Digest & unit test sync | After verification | Confirm exact **BLAKE3** digest (not SHA-256) of the official JAR using `std.hash.blake3` / `b3sum`; update `LOMBOKS` length & entries in `cli/typed.blood:242-243` and assertions in `cli/lombok_edge_tests.blood:323-334`. | Mixing up SHA-256 and BLAKE3, or flipping `1.18.30`/`1.18.32` from rejected to accepted without per-version config/rewrite handling. |

## Gaps & Next Actions (Outside Pure-Authoring)

- **`1.18.30` (`JustAuth`, `testcontainers-java`) and `1.18.32` (`webmagic`):** do **not** add to `LOMBOKS` as-is. Enabling them natively requires either (a) version-keyed defaults (`addLombokGeneratedAnnotation = false` unless configured `true`) and keeping/fixing `1.18.30` `@SneakyThrows` handling, or (b) leaving them as `javac` fallbacks (`"another version of Lombok: $p"`).
- **`1.18.38` direct re-run:** not cached locally; verify byte-equality once cached if desired.
- **Unverified older pins (`1.16.14`, `1.18.4`, `1.18.12`, `1.18.22`):** not cached locally; remain `javac` fallbacks until obtained and run through the matrix above.
- **Pure-authoring note:** No compiler, tool, or test was executed during this audit (`blood`, `bb.sh`, `javac`, `redeye`, and `git push` were not run).
