"""Static parsing for the experimental named prompt catalog.

Listing does not render prompts or access skill providers.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class CatalogEntry:
    """A catalog definition; paths are relative to the project root."""

    name: str
    kind: str
    prompt: Path
    harness: str | None = None
    manifest: Path | None = None
    variables: tuple[tuple[str, str], ...] = ()


class _UniqueLoader(yaml.SafeLoader):
    """Reject duplicate mapping keys instead of silently picking one."""


def _unique_mapping(loader: _UniqueLoader, node: yaml.MappingNode) -> dict[Any, Any]:
    loader.flatten_mapping(node)
    result: dict[Any, Any] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)
        try:
            duplicate = key in result
        except TypeError as exc:
            raise ValueError("Configuration mapping keys must be scalar") from exc
        if duplicate:
            raise ValueError(f"Duplicate configuration key: {key}")
        result[key] = loader.construct_object(value_node)
    return result


_UniqueLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _unique_mapping
)


def _path(root: Path, value: Any, label: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty relative path")
    path = Path(value)
    if path.is_absolute() or ".." in path.parts or path == Path("."):
        raise ValueError(f"{label} must be a relative path without traversal")
    if not (root / path).resolve().is_relative_to(root.resolve()):
        raise ValueError(f"{label} must not resolve outside the project root")
    return path


def list_catalog(project_root: Path) -> tuple[CatalogEntry, ...]:
    """Read and validate catalog definitions without rendering or network access.

    Outputs need not exist. Existing symlinks may not escape the project root.
    This experimental API does not verify artifacts or protect later file reads
    from changes after listing.
    """
    config_path = project_root / ".spb" / "config.yaml"
    config = yaml.load(config_path.read_text(encoding="utf-8"), Loader=_UniqueLoader)
    if not isinstance(config, dict):
        raise ValueError("Configuration must be a mapping")
    catalog = config.get("prompts", {})
    if not isinstance(catalog, dict):
        raise ValueError("prompts must be a mapping")
    entries: list[CatalogEntry] = []
    for name, definition in catalog.items():
        if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", name):
            raise ValueError(f"Invalid catalog name: {name}")
        if not isinstance(definition, dict):
            raise ValueError(f"Catalog entry {name} must be a mapping")
        kind = definition.get("kind")
        if kind == "source":
            required, allowed = (
                {"kind", "prompt", "harness"},
                {"kind", "prompt", "harness", "variables"},
            )
        elif kind == "artifact":
            required = allowed = {"kind", "prompt", "manifest"}
        else:
            raise ValueError(f"Unsupported catalog kind for {name}: {kind}")
        if not required <= definition.keys() or not definition.keys() <= allowed:
            raise ValueError(f"Invalid fields for catalog entry {name}")
        prompt = _path(project_root, definition["prompt"], "Catalog prompt")
        if kind == "source":
            harness = definition["harness"]
            supported = config.get("support_harness")
            if (
                not isinstance(harness, str)
                or not isinstance(supported, list)
                or harness not in supported
            ):
                raise ValueError(f"Unsupported catalog harness: {harness}")
            variables = definition.get("variables", {})
            if not isinstance(variables, dict) or any(
                not isinstance(k, str) or not isinstance(v, str)
                for k, v in variables.items()
            ):
                raise ValueError(
                    f"Catalog variables for {name} must map strings to strings"
                )
            entries.append(
                CatalogEntry(
                    name,
                    kind,
                    prompt,
                    harness,
                    variables=tuple(sorted(variables.items())),
                )
            )
        else:
            manifest = _path(project_root, definition["manifest"], "Catalog manifest")
            entries.append(CatalogEntry(name, kind, prompt, manifest=manifest))
    return tuple(sorted(entries, key=lambda entry: entry.name))
