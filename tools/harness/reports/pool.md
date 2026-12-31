# Pool Optimization Report (`classfile/`)

Status: **Patches 01–05 implemented and proven in standalone microbenchmarks; integrating and verifying in `pf-pool` (`redeye`) now.**

## Profile Breakdown (`df.sample` & `cps.sample`)
- `df.sample` (Dialogflow proto): **11,561 active CPU samples**, `redeye.classfile` inclusive = **563 samples (4.87%)**.
  - `ConstPool.sym_mutf8`: 137 (1.19%) — of which `find_text` 74, `xxh64` 27, `xxh64_long` 23
  - `ConstPool.find_text`: 93 (0.80%, 85 self)
  - `MethodBuilder.invoke`: 75 (0.65%) — `sig_of` 30, `with_constant` 24, `pop_arguments` 18
  - `MethodBuilder.begin`: 58 (0.50%, 20 self) — `sig_of` 25, `sync` 6, `snapshot` 6
  - `ConstPool.sig_of`: 55 (0.48%) — `parse_type` 52
  - `ConstPool.parse_type`: 53 (0.46%, 28 self) — `sym_within` 24
  - `ConstPool.node`: 48 (0.42%, 48 self)
  - `MethodBuilder.finish_open`: 44 (0.38%, 16 self) — `Blob.begin_attr` 16
  - `MethodBuilder.with_constant`: 40 (0.35%) — `ConstPool.place` 29
  - `ConstPool.sym`: 40 (0.35%, 40 self — inlined `is_plain`)
  - `ConstPool.serialize`: 31 (0.27%) — `reserve` 11, `memmove` 10
  - `Blob.end_attrs`: 27 (0.23%, 27 self)
  - `Blob.begin_attr`: 21 (0.18%)
- `cps.sample` (common protos): **25,599 active CPU samples**, `redeye.classfile` inclusive = **638 samples (2.49%)**.

## Patches & Standalone Microbenchmark Results
All standalone benchmarks live in `bench/main.blood`, verified with `./bench check` (`ALL CHECKS PASSED`) on real Dialogflow/protobuf strings & descriptors plus nasty edge cases (empty, 1-byte, 2..17 bytes, NUL at indices 0/1/3/7/8/9/15/16, non-ASCII BMP 2-byte `é` and 3-byte `中`, non-BMP 4-byte emoji `😀`, lengths 63/64/65/4095/4096/4097 including trailing NUL at 4096, malformed descriptors, and stack type mismatches). Patches apply in order 01 → 05 (`05-method-hotpaths.patch` is independent of `cp.blood`).

| Patch | Files | Idea | Profile Share (`df.sample`) | Small Program Instructions (Before → After) | Delta |
|---|---|---|---|---|---|
| `patches/01-fast-sym-hash.patch` | `classfile/cp.blood` | Fuse 8-byte `is_plain` check with a fast 8-byte-at-a-time multiply-xor hash in `ConstPool.sym` (single pass instead of `is_plain` + `xxh64`); inline `sym_mutf8_hashed`/`sym_within_hashed` | `sym` + `sym_mutf8` + `find_text`: ~1.7% | `182,385,248` → `126,012,902` (37.6M → 27.5M cycles) | **-30.9% insns** (-26.7% cycles) |
| `patches/02-direct-class-string-and-node-hash.patch` | `classfile/cp.blood` | Cache `TAG_CLASS` directly in unused `CpNode.array` on `TAG_UTF8` nodes (`k_class_of`) and `TAG_STRING` in `CpNode.c` (`k_string_of`), removing all `TAG_CLASS`/`TAG_STRING` entries from `cp.table`; simplify `hash_operands` (3 → 2 muls); `@inline` `member_of`, `reserve`, and fast paths of `place`, `sig_of`, `v_desc` | `node` + `k_class` + `place` + `sig_of` + `find_text`: ~1.5% | `162,976,425` → `122,854,161` (49.2M → 27.7M cycles) | **-24.6% insns** (-43.7% cycles) |
| `patches/03-fast-parse-type.patch` | `classfile/cp.blood` | 8-byte SWAR `;` search (`find_semi`) + `sym_within_hashed` in `ConstPool.parse_type` | `parse_type` + `sig_of`: ~0.48% | `385,964,386` → `211,569,804` (80.7M → 35.4M cycles) | **-45.2% insns** (-56.2% cycles) |
| `patches/04-cached-attr-names.patch` | `classfile/cp.blood`, `classfile/blob.blood`, `classfile/method.blood` | Lazy-cache `Code`, `LineNumberTable`, `StackMapTable` `u32` constants on `ConstPool`; add `@inline Blob.begin_attr_k`, `@inline Blob.begin_attrs`/`end_attrs`/`end_attr` | `Blob.begin_attr` + `end_attrs` + `finish_open`: ~0.6% | Eliminates 2–3 `cp.sym(...)` calls per method (covered by `01` hash/probe cost) | Tested in `redeye` |
| `patches/05-method-hotpaths.patch` | `classfile/method.blood` | Streamline `MethodBuilder.begin` (populate `locals`/`seen`/`vars`/`changes`/Snapshot 0 directly without per-param `new_local` + `sync` + `snapshot`); batch stack check + single `truncate`/`depth` update in `pop_arguments` | `MethodBuilder.begin` + `pop_arguments`: ~0.66% | `230,961,931` → `181,112,507` (`pop_arguments`) | **-21.6% insns** |

## Risks & Notes
- **Patch 01**: Custom 64-bit multiply-xor hash replaces `xxh64` for `ConstPool` text interning. Exact byte-equality is still checked via `std.bytes.eq` on hash match, so hash collisions cannot affect correctness, only probe length. Tested on real Java class names/descriptors with zero slowdown and identical constant IDs.
- **Patch 02**: Reuses `CpNode.array` (otherwise only used on `TAG_CLASS` nodes) and `CpNode.c` (otherwise unused on `TAG_UTF8` nodes). Safe because `k_class_of` and `k_string_of` are only called with `TAG_UTF8` node IDs, and `node()` is never called with `TAG_UTF8`. All seeded constant IDs (`K_INIT`..`K_METHOD_HANDLE`) remain unchanged.
- **Patch 05**: `pop_arguments` fast path assumes that if all `TAKES` checks pass, the total word width of the popped operands equals `cp.sigs[sig]`. This holds because only `V_LONG` and `V_DOUBLE` have width 2, and `TAKES[V_LONG]` / `TAKES[V_DOUBLE]` exclusively match `V_LONG` / `V_DOUBLE`. Any underflow or type mismatch falls back to `pop_arguments_slow`.

## Redeye Full-Build & Verification Results
(Pending `bb.sh check --all-errors`, 1 full build of `redeye`, Dialogflow + 10-repo byte-for-byte comparison via `rd.py`, and `/usr/bin/time -l` measurement.)
