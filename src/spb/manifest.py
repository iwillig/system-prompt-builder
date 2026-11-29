"""Public manifest construction for rendered prompt artifacts."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from spb.compression import CompressionResult
from spb.rendering import RenderedPrompt


def build_manifest(
    prompt: Path,
    harness: str,
    result: RenderedPrompt,
    compression: CompressionResult | None = None,
    *,
    include_nonsecret_variables: bool = False,
) -> dict[str, Any]:
    """Build a version 1 manifest; writing or publishing is the caller's job.

    Variable values can contain secrets, so only their names are recorded by
    default. The legacy opt-in uses name-based redaction, not a security boundary.
    """

    def digest(value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    secret_words = ("password", "secret", "token", "key")
    visible = {
        name: value
        for name, value in result.variables.items()
        if include_nonsecret_variables
        and not any(word in name.lower() for word in secret_words)
    }
    redacted = [name for name in result.variables if name not in visible]
    manifest: dict[str, Any] = {
        "manifest_version": 1,
        "name": result.name,
        "version": result.version,
        "source": str(prompt),
        "harness": harness,
        "rendered_sha256": digest(result.content),
        "variables": visible,
        "redacted_variables": redacted,
        "skills": [
            {
                "reference": s.reference,
                "path": str(s.path),
                "sha256": s.sha256,
                "revision": s.revision,
            }
            for s in result.skills
        ],
        "fragments": [
            {"alias": f.alias, "path": str(f.path), "sha256": f.sha256, "mode": f.mode}
            for f in result.fragments
        ],
    }
    if result.source_sha256 is not None:
        manifest["source_sha256"] = result.source_sha256
    if result.layout is not None:
        manifest["layout"] = {
            "path": str(result.layout.path),
            "sha256": result.layout.sha256,
        }
    if compression is not None:
        manifest["compression"] = {
            "compressor": compression.compressor,
            "settings": compression.settings,
            "sha256": digest(compression.content),
        }
    return manifest
