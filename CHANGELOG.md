# Changelog

All notable changes to System Prompt Builder are recorded in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.5.0] - 2026-12-01

### Added

- Named catalog resolution for source prompts and verified artifacts, including
  legacy and version 1 manifests, previously released in 0.5.0rc1.
- A public manifest builder with variable values hidden by default, and
  structured source and artifact provenance.

### Changed

- Rendered manifests carry a format version and record the prompt source hash
  captured at render time. The CLI keeps its existing variable-redaction
  behavior; do not rely on name-based redaction to protect secrets.

### Limitations

- Catalogs and manifests are trusted input. Hash verification does not prove
  authorship, and concurrent filesystem changes are not protected against.
- The resolver API is experimental; the SCAM integration is not yet complete.

## [0.5.0rc1] - 2026-11-29

### Added

- Experimental named catalog resolution for source prompts and verified
  artifacts, including legacy and version 1 manifests.
- A public manifest builder with variable values hidden by default, and
  structured source and artifact provenance.

### Changed

- Rendered manifests now carry a format version and record the prompt source
  hash captured at render time. The CLI keeps its existing variable-redaction
  behavior; do not rely on name-based redaction to protect secrets.

### Limitations

- Catalogs and manifests are trusted input. Hash verification does not prove
  authorship, and concurrent filesystem changes are not protected against.
- The resolver API is experimental; the SCAM integration is not yet complete.

## [0.4.0] - 2026-11-29

### Added

- Experimental named prompt catalog configuration and the
  `spb.catalog.list_catalog()` API for static validation and listing of source
  and artifact entries. Listing does not render prompts or contact providers.
- Project validation checks configured catalog entries, including duplicate
  keys, unsupported fields and paths that escape the project root.

### Limitations

- Catalog source resolution, artifact verification and SCAM integration are not
  yet implemented. The catalog API and schema remain experimental.

## [0.3.3] - 2026-11-28

### Changed

- Install evaluation dependencies by default, and verify clean installations
  without requiring model credentials.
- Update the Homebrew formula and its evaluation dependency checks.
- Use Python 3.15 for the development and CI environments.

## [0.3.2] - 2026-11-12

### Added

- Configure prompt and harness targets for `spb render`, and artifact links for
  `spb link`, so both commands can run without positional arguments.
- `spb init` creates an empty `.spb/evals/` directory for evaluation suites.

### Changed

- Validate configured render targets and links before use, and check all links
  before creating any in a batch.

## [0.3.1] - 2026-11-10

### Added

- Added `just install-dev` to run the editable checkout as `spb` from any
  directory, without keeping a separate pipx copy on the same command name.
- System prompts can select reusable fragments and place them through a
  separate layout. The manifest records each fragment's source and digest.
- Template-mode fragments can use `{{project}}` to read `project_name` from
  project configuration, and `{{version}}` to read the prompt's own version.
  Both names are reserved against declared variables and `--var`.
- `--compress` now supports fragment-aware compression. Prompts using
  fragments list `compressible_fragments` aliases; only those fragments are
  compressed while all other text stays byte-identical. The manifest records
  the compressed aliases with input and output digests.
- Added `--compress-rate` to `spb render` and `spb eval compare` to set the
  target fraction of original tokens to keep (default 0.5). LLMLingua now
  loads one shared CPU-compatible model; override it with
  `SPB_LLMLINGUA_MODEL` and `SPB_LLMLINGUA_DEVICE`.

### Changed

- Default render, evaluation, and benchmark artifacts now go under `.spb/build/`.
  Existing `build/` artifacts are not moved; update links and render again.
- `spb init` now creates a starter prompt with a fragment and layout.
- The Python assistant prompt uses the configured project name in its identity.

## [0.3.0] - 2026-10-27

### Added

- Prompt bodies can group their Markdown into named pseudo-XML sections. A
  front-matter `layout` path selects a per-prompt layout under `.spb/layouts/`
  that arranges the rendered sections through `{{{sections.<name>}}}` slots.
  Section content is plain Markdown; XML-like tags are reserved for section
  structure. `sections` is now a reserved variable name, and manifests record
  the layout path and digest when a layout is used. Sections are extracted
  with the new `sloppy-xml` dependency without XML entity resolution or
  escaping.

### Changed

- The hosted documentation now uses the Furo theme, which follows the reader's
  color-scheme preference and provides a light and dark toggle.

## [0.2.1] - 2026-10-26

### Changed

- Prompt sources and local skills now live under `.spb/`. Move existing
  `prompts/` and `skills/` files there and update local provider paths and
  prompt arguments before validating or rendering.

## [0.2.0] - 2026-10-26

### Added

- Added `spb init` to create a safe starter project for a selected harness.
- Added a maintained changelog as the source for GitHub release notes.

### Changed

- Project configuration now requires snake_case keys, harness names, provider
  names, and prompt variable names. Existing projects must rename those fields
  and replace `pi-agent` with `pi_agent` in configuration and render commands.
  New artifacts use `build/pi_agent/`; existing artifacts are not moved.
- Published installation guidance now covers PyPI installation and upgrades
  with both `uv` and `pipx`.

## [0.1.1] - 2026-10-26

### Added

- Added PyPI packaging and trusted publishing through GitHub Actions.
- Added automatic publication of the Sphinx documentation site.
- Added ECA prompt and OpenTelemetry integration guidance.

### Changed

- Expanded the hosted documentation into user guides for configuration, prompt
  authoring, CLI usage, evaluation, integrations, and development.
- Added release checks that keep package versions, Git tags, and built
  distributions consistent.

## [0.1.0] - 2026-10-25

### Added

- Added prompt project validation and harness-specific rendering.
- Added local and commit-pinned Git skill providers.
- Added versioned artifact manifests with source, skill, variable, and rendered
  prompt provenance.
- Added optional LLMLingua compression and compression quality comparisons.
- Added direct-model DeepEval suites and versioned prompt benchmarks.
- Added symbolic linking for generated prompt artifacts.

[Unreleased]: https://github.com/iwillig/system-prompt-builder/compare/v0.3.2...HEAD
[0.3.2]: https://github.com/iwillig/system-prompt-builder/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/iwillig/system-prompt-builder/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/iwillig/system-prompt-builder/compare/v0.2.1...v0.3.0
[0.2.1]: https://github.com/iwillig/system-prompt-builder/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/iwillig/system-prompt-builder/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/iwillig/system-prompt-builder/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/iwillig/system-prompt-builder/tree/v0.1.0
