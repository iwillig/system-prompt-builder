"""Resolve named source prompts and verify rendered artifacts.

Catalogs, prompts, and manifests are trusted instructions. A matching hash
establishes consistency with a manifest, not its authenticity.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import yaml

from spb.catalog import _UniqueLoader, list_catalog
from spb.rendering import render_prompt


@dataclass(frozen=True)
class SourcePart:
    """Identity of an input used by a live source render."""

    name: str
    sha256: str
    revision: str | None = None


@dataclass(frozen=True)
class PromptResolution:
    """Literal prompt text and bounded, non-secret identity information."""

    catalog_name: str
    mode: str
    name: str
    version: str
    harness: str
    content: str
    sha256: str
    spb_version: str | None
    source: str | None
    manifest_version: int | None
    layout: SourcePart | None = None
    fragments: tuple[SourcePart, ...] | None = None
    skills: tuple[SourcePart, ...] | None = None
    artifact_variant: str | None = None
    source_sha256: str | None = None


def _manifest_part(value: object, name_key: str) -> SourcePart:
    if not isinstance(value, dict):
        raise ValueError("Invalid artifact input provenance")
    name, sha256 = value.get(name_key), value.get("sha256")
    revision = value.get("revision")
    if (
        not isinstance(name, str)
        or not name
        or not isinstance(sha256, str)
        or not re.fullmatch(r"[0-9a-f]{64}", sha256)
        or (revision is not None and not isinstance(revision, str))
    ):
        raise ValueError("Invalid artifact input provenance")
    return SourcePart(name, sha256, revision)


def _manifest_parts(
    manifest: dict[str, object], key: str, name_key: str
) -> tuple[SourcePart, ...] | None:
    if key not in manifest:
        return None
    values = manifest[key]
    if not isinstance(values, list):
        raise ValueError("Invalid artifact input provenance")
    return tuple(_manifest_part(value, name_key) for value in values)


def _installed_version() -> str | None:
    try:
        return version("system-prompt-builder")
    except PackageNotFoundError:
        return None


def resolve_catalog_prompt(
    project_root: Path, name: str, *, expected_harness: str
) -> PromptResolution:
    """Resolve one catalog entry; source rendering may access Git and caches.

    Artifact verification reads exact UTF-8 bytes and accepts version 1 and
    known unversioned manifests. It does not authenticate the manifest.
    """
    root = Path(project_root).resolve()
    entries = {entry.name: entry for entry in list_catalog(root)}
    if name not in entries:
        raise ValueError(f"Unknown catalog prompt: {name}")
    entry = entries[name]
    if entry.kind == "source":
        if entry.harness != expected_harness:
            raise ValueError("Prompt harness does not match expected harness")
        result = render_prompt(
            root,
            root / entry.prompt,
            harness=entry.harness,
            variables=dict(entry.variables),
        )
        data = result.content.encode("utf-8")
        return PromptResolution(
            name,
            entry.kind,
            result.name,
            result.version,
            entry.harness,
            result.content,
            hashlib.sha256(data).hexdigest(),
            _installed_version(),
            str(entry.prompt),
            None,
            layout=SourcePart(str(result.layout.path), result.layout.sha256)
            if result.layout
            else None,
            fragments=tuple(SourcePart(f.alias, f.sha256) for f in result.fragments),
            skills=tuple(
                SourcePart(s.reference, s.sha256, s.revision) for s in result.skills
            ),
            source_sha256=result.source_sha256,
        )

    assert entry.manifest is not None
    manifest = yaml.load((root / entry.manifest).read_bytes(), Loader=_UniqueLoader)
    if not isinstance(manifest, dict):
        raise ValueError("Artifact manifest must be a mapping")
    manifest_version = manifest.get("manifest_version")
    if "manifest_version" in manifest and (
        type(manifest_version) is not int or manifest_version != 1
    ):
        raise ValueError("Unsupported artifact manifest version")
    for key in ("name", "version", "harness", "rendered_sha256"):
        if not isinstance(manifest.get(key), str) or not manifest[key]:
            raise ValueError(f"Invalid artifact manifest field: {key}")
    if manifest["harness"] != expected_harness:
        raise ValueError("Prompt harness does not match expected harness")
    expected = manifest["rendered_sha256"]
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("Invalid artifact hash")
    source_hash = manifest.get("source_sha256")
    if source_hash is not None and (
        not isinstance(source_hash, str)
        or not re.fullmatch(r"[0-9a-f]{64}", source_hash)
    ):
        raise ValueError("Invalid artifact source hash")
    data = (root / entry.prompt).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    variant = "rendered"
    if digest != expected:
        compression = manifest.get("compression")
        if not isinstance(compression, dict) or compression.get("sha256") != digest:
            raise ValueError("Artifact hash mismatch")
        if not isinstance(compression.get("compressor"), str) or not isinstance(
            compression.get("settings"), dict
        ):
            raise ValueError("Invalid compression metadata")
        variant = "compressed"
    content = data.decode("utf-8")
    source = manifest.get("source")
    if source is not None and (not isinstance(source, str) or not source):
        raise ValueError("Invalid artifact source")
    layout = (
        _manifest_part(manifest["layout"], "path") if "layout" in manifest else None
    )
    fragments = _manifest_parts(manifest, "fragments", "alias")
    skills = _manifest_parts(manifest, "skills", "reference")
    return PromptResolution(
        name,
        entry.kind,
        manifest["name"],
        manifest["version"],
        manifest["harness"],
        content,
        digest,
        _installed_version(),
        source,
        manifest_version,
        layout=layout,
        fragments=fragments,
        skills=skills,
        artifact_variant=variant,
        source_sha256=source_hash,
    )
