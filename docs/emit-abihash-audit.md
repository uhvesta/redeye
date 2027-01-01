# Emit ABI Hash & Incremental Cache Audit

Audit of `emit/jparse.blood` (`file_abi_hash`, `fnv1a_type_decl_abi`, `file_ref_names`) and `emit/incremental.blood` (`IncrementalTarget.compile`) on `fix/redeye-wave2-candidate` (`8d3b3c3`).

## 1. Fixed in This Branch (`emit/jparse.blood`)

1. **Annotation interface implicit constant fields omitted from ABI hash (`fnv1a_type_decl_abi`, line 3027)**
   - **Bug**: `let is_iface = kind_tag == 2` only matched `TypeKind.Interface` (`2`), omitting `TypeKind.Annotation` (`5`).
   - **Why it matters**: Per JLS §9.6.1 and §9.3, every field declared in an annotation interface (`@interface`) is implicitly `public`, `static`, and `final`. Because `parse_type_decl_after_mods` stores raw parsed modifiers without synthesizing `ACC_FINAL`, changing `@interface Meta { int CODE = 1; }` to `CODE = 2;` skipped initializer hashing and produced the same `file_abi_hash`, causing a false `is_body_only` hit and stale dependent bytecode.
   - **Fix**: `let is_iface = kind_tag == 2 || kind_tag == 5`.

2. **Interface / annotation method `has_body` omitted from ABI hash (`fnv1a_type_decl_abi`, methods loop)**
   - **Bug**: `parse_annotations_and_mods_rich` (line 994) discards the `default` modifier keyword, and `emit/bytecode.blood` (lines 6798–6803) derives `ACC_ABSTRACT` for `ACC_INTERFACE` types directly from `!m.has_body`. `fnv1a_type_decl_abi` did not hash `m.has_body`.
   - **Why it matters**: Per JLS §9.4, converting `interface Svc { int get(); }` to `interface Svc { default int get() { return 1; } }` (or vice versa) changes whether the method is abstract and alters binary/source compatibility, yet left `file_abi_hash` unchanged.
   - **Fix**: When `is_iface`, hash `if m.has_body { 1 } else { 0 }`. Body-only edits to an existing `default` method keep `m.has_body == true` and still preserve the ABI hash.

3. **Annotation element `default` values omitted from ABI hash (`fnv1a_type_decl_abi`, methods loop)**
   - **Bug**: Per JLS §9.6.2, `parse_type_decl_after_mods` (lines 1409–1413) records an annotation element's `default <ElementValue>;` expression in `RichParsedUnit.annotation_defaults` and as `Stmt.Return(true, def_expr, mline)` inside `m.body` (with `has_body: false`). Because `fnv1a_type_decl_abi` only inspects `ParsedUnit` and ignores `m.body`, adding, removing, or changing a `default` value produced the exact same `file_abi_hash`.
   - **Fix**: When `kind_tag == 5 && !m.has_body`, hash `m.body.len()` and each `Stmt.Return` expression via `fnv1a_expr(..., MAX_ABI_HASH_DEPTH)`.

Tests for all three fixes (including nested `@interface`, array defaults, and default-method body stability) are in `emit/abi_hash_edge_tests.blood`.

## 2. Other Findings in `emit/jparse.blood` (Documented, Not Changed)

- **`ParsedUnit` vs `RichParsedUnit` gap**: `file_abi_hash` only receives `ParsedUnit`, so data kept exclusively in `RichParsedUnit` is invisible to the hash:
  - Generic type arguments in supertypes, interfaces, fields, and method signatures (`super_type_asts`, `iface_type_asts`, `field_type_asts`, `method_sig_asts`).
  - Type parameter bounds (`type_param_decls`, `method_type_param_decls`).
  - Annotation arguments (`type_annotations`, `field_annotations`, `method_annotations`, `param_annotations`) — only annotation names are hashed.
  - Parameter annotations are not present on `ParamDecl`.
  - Supporting these requires either hashing `RichParsedUnit` (new API or overload) or copying signature metadata onto `ParsedUnit`.
- **Parser-discarded syntax**:
  - `throws` clauses on constructors and methods are consumed and discarded (`parse_type_decl_after_mods`, lines 1348–1353 and 1401–1406).
  - `import static` is discarded (`line 1066`), so `import a.B;` and `import static a.B;` hash identically.
  - `sealed` and `non-sealed` modifiers are discarded (`lines 992–995`), though `permits` is hashed.
- **Depth truncation & non-constant expression bodies**:
  - `fnv1a_type_decl_abi` and `fnv1a_expr` cap recursion at `MAX_ABI_HASH_DEPTH = 32` and mix sentinel `999` on truncation (safe against stack overflow; theoretical collision only beyond depth 32).
  - `Expr.Lambda` (block body), `Expr.SwitchExpr` (block arm), and `Expr.AnonClass` hash only statement/method counts (not JLS §4.12.4 constant expressions, though still legal in arbitrary `final` field initializers).
- **Over-invalidation (conservative, safe)**:
  - Explicit vs implicit modifiers on interface / `@interface` fields (e.g., `int X = 1;` vs `public static final int X = 1;`) produce different `f.modifiers` and therefore different hashes.
- **`file_ref_names` coverage gaps (lines 3367–3424)**:
  - Does not recurse into `t.nested_types`, so references made solely inside nested classes/interfaces/enums/records/@interfaces are missed.
  - `collect_expr_refs` falls through `_ => {}` for `Expr.QualifiedNew`, `Expr.AnonClass`, `Expr.MethodRef`, and `Expr.ArrayInit`.
  - `collect_stmts_refs` does not inspect `Stmt.Switch` case labels/patterns, and `file_ref_names` skips field/constructor/method annotations.
  - Shared with `cli/worker_loop.blood`; left untouched here to avoid altering worker invalidation behavior without coordinated testing.

## 3. Risks in `emit/incremental.blood` (`IncrementalTarget.compile`)

1. **Deleted files do not invalidate dependents**:
   - Pass 1 iterates only over the current `files` list. If a previously cached file is removed from `files`, its `defined_types` are never added to `changed_abi_names`, so unchanged dependents stay `status == 0` and reuse stale `.class` bytes.
2. **`major_version` is not part of the cache key**:
   - Calling `target.compile(files, 61)` followed by `target.compile(files, 65)` hits `content_hash == ch` for every file and silently returns cached classfiles emitted with major version `61`.
3. **`unit_defined_names` omits nested types (lines 36–46)**:
   - Only top-level `unit.types[i].name` (and `package.Name`) are recorded. Combined with `file_ref_names` skipping `nested_types`, edits to or references to nested types can miss invalidation when the enclosing top-level name is not separately referenced.
4. **Non-transitive (single-pass) invalidation (lines 167–177)**:
   - Pass 2 invalidates only direct dependents whose `ref_names` intersect `changed_abi_names`. Multi-hop dependents (e.g., `C` referencing `B` which exposes/inherits an ABI element from `A`) are not recompiled unless `C` also names `A`.
5. **Conservative simple-name collision**:
   - `unit_defined_names` pushes unqualified simple names alongside `package.Name`. Two unrelated packages defining the same simple type name can trigger harmless over-invalidation.
6. **Duplicate paths & FNV-1a collision note**:
   - Duplicate `path` entries in a single `files` slice match the same `cidx` and emit duplicate `CachedFile` entries into `new_cache`.
   - `content_hash` uses 64-bit FNV-1a (`fnv1a_str`, length-prefixed). It is deterministic and fast for an in-memory cache, but non-cryptographic.
7. **Upgrade note for persisted ABI hashes**:
   - `IncrementalTarget` is in-memory and resets with the process, but any external/persisted cache storing `file_abi_hash` output (such as `cli/worker_loop.blood`) will see different hashes for `@interface` and `interface` declarations after this fix and should treat prior entries as invalidated on upgrade.

## 4. Verification Status

Pure-authoring task: Blood compiler (`blood`, `bb.sh`), `javac`, and `redeye` were **not** run. All edits and new tests are uncompiled and unrun.
