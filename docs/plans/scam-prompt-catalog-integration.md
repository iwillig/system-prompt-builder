# Named prompt catalog and SCAM integration plan

## Status and scope

Proposed implementation plan for System Prompt Builder (SPB) and its integration with SCAM. This document describes planned behavior, not an existing SPB interface. The companion plan is `../scam/docs/plans/system-prompt-builder-integration.md` when the repositories are siblings.

The user chose:

- An explicit named catalog in SPB configuration, referenced by SCAM agents.
- Support for both live SPB source rendering and pre-rendered artifacts.
- SPB as a required SCAM dependency.
- Both prompt modes allowed in SCAM evaluations, with exact prompt and provenance recorded.
- AGPL-3.0-or-later as SCAM's intended licensing direction, subject to confirming rights, notices, and licensing implications before release.

SPB owns prompt composition and its catalog contract. SCAM owns agent configuration, prompt application, model calls, sessions, and agent evaluations. SPB must not depend on SCAM.

## Current baseline

At SPB `57ea215d5edecc0bdab9ab50b4d0120ffdad2a79`, `.spb/config.yaml` supports `renders`, a list of prompt paths and harnesses, but has no explicit named catalog. `spb.rendering.render_prompt()` is a public API returning `RenderedPrompt`; it does not write a release, generate a CLI manifest, or enforce release-collision rules. CLI `spb render` builds a manifest and performs collision checks using private helpers in `spb.cli`. Git skill resolution may clone or fetch and modify `.spb/cache`.

## Proposed cross-project contract

The exact schema and function names below are proposals to validate during implementation. Stabilize them in SPB's public API and document them before SCAM consumes them.

### Catalog entries

Add a `prompts` mapping to `.spb/config.yaml` with stable catalog keys. A project may define a source entry or an artifact entry. Illustrative YAML:

```yaml
prompts:
  coding-live:
    kind: source
    prompt: .spb/prompts/coding.md
    harness: scam
    variables:
      response_style: concise
  coding-release:
    kind: artifact
    prompt: .spb/build/scam/coding.md
    manifest: .spb/build/scam/coding.manifest.yaml
```

Catalog key is the stable lookup name; prompt metadata `name` and semantic `version` are release identity and may differ from the key. Define identifier syntax, duplicate handling, path confinement and symlink behavior; reject unknown fields and ambiguous modes. Paths are relative to the SPB project root, not the caller's working directory. Require a harness on source entries; for artifact entries, derive and validate it from the manifest and allow an expected harness to be required by the caller. Variables use SPB's existing declarations and validation; don't put secrets in config.

Preserve existing `renders`, prompt format, CLI behavior and old project configurations. Catalog validation should validate configuration without forcing pre-rendered outputs to exist where that would break the existing validate-before-render workflow; resolution of a selected artifact must require files and verify them.

### Public resolution and provenance

Expose supported, versioned public APIs to:

1. Load/validate catalog entries and list their stable names without rendering, network calls, or cache mutation.
2. Resolve a selected source entry to the exact rendered UTF-8 text and structured provenance, using existing `render_prompt()` composition.
3. Resolve an artifact entry by reading the rendered file and manifest and verifying the exact file bytes against the manifest hash. Reject missing, malformed, mismatched, unsupported, or ambiguous artifacts; do not silently fall back to live rendering.
4. Return an immutable result including catalog key, mode, prompt name and version, harness, rendered content and SHA-256, source reference/hash where available, layout/fragment/skill hashes, SPB version, and safe variable metadata. Document absent and legacy fields explicitly.

Promote or refactor the manifest-building and verification functionality into a public API; do not require consumers to import `spb.cli._manifest`. Define a manifest format version and canonical hash rules, including UTF-8 bytes, newline handling, compressed artifact selection, and schema evolution. Existing 0.3.3 manifests lack an explicit schema version: define a tested legacy-reading policy before accepting them. The current CLI manifest has skill references and hashes but does not itself list resolved Git revision in each skill entry; add a backward-compatible representation when provenance is available rather than claiming that old manifests contain it.

Live resolution must not implicitly write a release or claim CLI release-collision checks occurred. Offer explicit artifact writing/verification APIs where needed. Document when source resolution can access Git/network, modify caches or require credentials, and how reproducible/offline operation is achieved. No automatic network access during catalog listing or static validation.

### Security and compatibility

- Treat SPB configuration, templates, local fragments, Git providers and rendered instructions as trusted input. Git skills can cause network access and cache writes; pinned revisions do not make content safe.
- Do not persist secret values by default. Existing name-based variable redaction is not a security boundary; define a conservative metadata policy shared with SCAM. Hashes do not encrypt values or prove provenance authenticity.
- Artifact hash verification proves agreement with the supplied manifest, not who authored it. Decide and document path traversal, symlink and artifact replacement protections; avoid check/read races where practical.
- Keep prompt text byte-preserving after SPB rendering; consumers must not interpret the final output as another template.
- Maintain Python 3.15 support and existing behavior for projects without a catalog.

## Implementation stages

1. **Contract and examples:** settle the catalog schema and typed public result objects, source/artifact semantics, harness matching, safe variable metadata, manifest versioning and legacy policy with the SCAM implementation. Document this as a versioned contract; add examples in SPB's existing documentation.
2. **Catalog parsing:** implement strict validation and listing. Test unknown fields, unsupported kinds, invalid names, duplicate identities, relative paths, traversal and symlinks, missing configuration, both old and new configs, no unintended Git/network, and deterministic results.
3. **Source resolution:** wrap the existing public renderer without altering its semantics. Expose rendered text and provenance, including fragment, layout and skill identity; test variables, harnesses, local and pinned Git providers, and clear offline/error behavior. Avoid mandatory artifact writes.
4. **Artifact resolution:** extract public manifest generation and verification from CLI behavior, implement hash and identity checks, define legacy and compression handling, and preserve CLI collision semantics. Test tampered text/manifest, missing outputs, unsupported versions and names, byte/newline differences and concurrent changes.
5. **Consumer contract and release:** add contract tests usable by SCAM for both modes; publish a compatible SPB release and pin or constrain SCAM to that released API. Assess the current default DeepEval dependency and Python/dependency compatibility; do not silently weaken the chosen required-dependency policy.
6. **Docs and quality:** update configuration, prompt-authoring, CLI and API docs with examples and trust boundaries. Run the repository's `just check`, documentation build, package checks, and cross-project integration tests.

## Cross-project acceptance criteria

- SCAM can resolve the same catalog name through the documented public API and receive deterministic literal content and provenance in source and artifact modes.
- Existing SPB projects and CLI workflows continue to work without catalog configuration.
- Tampered artifacts and unsupported manifests fail before agent execution.
- No public consumer relies on private CLI helpers; release collision checks are never misrepresented as having occurred during a live render.
- The documented privacy, network and licensing decisions are reviewed before publishing.
