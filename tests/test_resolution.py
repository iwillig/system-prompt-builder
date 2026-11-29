import hashlib
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from spb.cli import cli
from spb.manifest import build_manifest
from spb.rendering import RenderedPrompt, render_prompt
from spb.resolution import resolve_catalog_prompt


def test_public_manifest_hides_variable_values_by_default(tmp_path: Path) -> None:
    prompt = tmp_path / "prompt.md"
    prompt.write_text("source")
    rendered = RenderedPrompt(
        name="Example",
        version="1.0.0",
        content="literal",
        skills=(),
        variables={"style": "private value", "api_key": "secret"},
    )
    manifest = build_manifest(prompt, "scam_agent", rendered)
    assert manifest["variables"] == {}
    assert set(manifest["redacted_variables"]) == {"style", "api_key"}
    assert "secret" not in str(manifest)
    assert "private value" not in str(manifest)


def test_resolve_source_and_literal_content(tmp_path: Path) -> None:
    prompts = tmp_path / ".spb/prompts"
    prompts.mkdir(parents=True)
    (tmp_path / ".spb/config.yaml").write_text(
        "version: 1\nsupport_harness: [scam_agent]\n"
        "tool_provider_metadata: {scam_agent: {tools: []}}\n"
        "prompts:\n  live: {kind: source, prompt: .spb/prompts/a.md, "
        "harness: scam_agent}\n"
    )
    (prompts / "a.md").write_text(
        "---\nname: Example\nversion: 1.0.0\nskills: []\n---\nLiteral {% if x %}.\n"
    )
    result = resolve_catalog_prompt(tmp_path, "live", expected_harness="scam_agent")
    assert "{% if x %}" in result.content
    assert result.sha256 == hashlib.sha256(result.content.encode()).hexdigest()
    with pytest.raises(ValueError, match="harness"):
        resolve_catalog_prompt(tmp_path, "live", expected_harness="pi_agent")


def test_resolve_legacy_artifact_and_reject_tampering(tmp_path: Path) -> None:
    spb = tmp_path / ".spb"
    spb.mkdir()
    (spb / "config.yaml").write_text(
        "prompts:\n  release: {kind: artifact, prompt: .spb/a.md, "
        "manifest: .spb/a.yaml}\n"
    )
    data = b"Hello\r\n{{ literal }}\n"
    (spb / "a.md").write_bytes(data)
    manifest = {
        "name": "Example",
        "version": "1.0.0",
        "harness": "scam_agent",
        "rendered_sha256": hashlib.sha256(data).hexdigest(),
    }
    (spb / "a.yaml").write_text(yaml.safe_dump(manifest))
    result = resolve_catalog_prompt(tmp_path, "release", expected_harness="scam_agent")
    assert result.content.encode() == data
    assert result.manifest_version is None
    assert result.fragments is None and result.skills is None
    with pytest.raises(FrozenInstanceError):
        result.content = "modified"
    with pytest.raises(ValueError, match="harness"):
        resolve_catalog_prompt(tmp_path, "release", expected_harness="pi_agent")
    compressed = b"short prompt\n"
    manifest["manifest_version"] = 1
    manifest["compression"] = {
        "sha256": hashlib.sha256(compressed).hexdigest(),
        "compressor": "none",
        "settings": {},
    }
    (spb / "a.yaml").write_text(yaml.safe_dump(manifest))
    (spb / "a.md").write_bytes(compressed)
    compressed_result = resolve_catalog_prompt(
        tmp_path, "release", expected_harness="scam_agent"
    )
    assert compressed_result.manifest_version == 1
    assert compressed_result.artifact_variant == "compressed"
    (spb / "a.md").write_bytes(b"changed")
    with pytest.raises(ValueError, match="hash mismatch"):
        resolve_catalog_prompt(tmp_path, "release", expected_harness="scam_agent")
    manifest["manifest_version"] = 2
    (spb / "a.yaml").write_text(yaml.safe_dump(manifest))
    with pytest.raises(ValueError, match="manifest version"):
        resolve_catalog_prompt(tmp_path, "release", expected_harness="scam_agent")


def test_manifest_uses_the_source_snapshot_read_by_renderer(tmp_path: Path) -> None:
    spb = tmp_path / ".spb"
    (spb / "prompts").mkdir(parents=True)
    (spb / "config.yaml").write_text(
        "version: 1\nsupport_harness: [scam_agent]\n"
        "tool_provider_metadata: {scam_agent: {tools: []}}\n"
    )
    path = spb / "prompts/a.md"
    original = "---\nname: Example\nversion: 1.0.0\nskills: []\n---\nOriginal.\n"
    path.write_text(original)
    rendered = render_prompt(tmp_path, path, harness="scam_agent")
    path.write_text("changed after rendering")
    manifest = build_manifest(path, "scam_agent", rendered)
    assert manifest["source_sha256"] == hashlib.sha256(original.encode()).hexdigest()


def test_rejects_duplicate_manifest_keys_and_missing_artifact(tmp_path: Path) -> None:
    spb = tmp_path / ".spb"
    spb.mkdir()
    (spb / "config.yaml").write_text(
        "prompts:\n  release: {kind: artifact, prompt: .spb/a.md, "
        "manifest: .spb/a.yaml}\n"
    )
    manifest = spb / "a.yaml"
    manifest.write_text("name: one\nname: two\n")
    with pytest.raises(ValueError, match="Duplicate"):
        resolve_catalog_prompt(tmp_path, "release", expected_harness="scam_agent")
    manifest.write_text(
        yaml.safe_dump(
            {
                "name": "Example",
                "version": "1.0.0",
                "harness": "scam_agent",
                "rendered_sha256": "0" * 64,
            }
        )
    )
    with pytest.raises(FileNotFoundError):
        resolve_catalog_prompt(tmp_path, "release", expected_harness="scam_agent")


def test_cli_artifact_matches_live_catalog_resolution(tmp_path: Path) -> None:
    spb = tmp_path / ".spb"
    (spb / "prompts").mkdir(parents=True)
    (spb / "config.yaml").write_text(
        "version: 1\nsupport_harness: [scam_agent]\n"
        "tool_provider_metadata: {scam_agent: {tools: []}}\n"
        "prompts:\n"
        "  live: {kind: source, prompt: .spb/prompts/a.md, harness: scam_agent}\n"
        "  release: {kind: artifact, prompt: .spb/build/scam_agent/a.md, "
        "manifest: .spb/build/scam_agent/a.manifest.yaml}\n"
    )
    (spb / "prompts/a.md").write_text(
        "---\nname: Example\nversion: 1.0.0\nskills: []\n---\nLiteral {{x}}.\n"
    )
    live = resolve_catalog_prompt(tmp_path, "live", expected_harness="scam_agent")
    assert (
        live.source_sha256
        == hashlib.sha256((spb / "prompts/a.md").read_bytes()).hexdigest()
    )
    result = CliRunner().invoke(
        cli,
        [
            "render",
            str(spb / "prompts/a.md"),
            "--harness",
            "scam_agent",
            "--project-root",
            str(tmp_path),
        ],
    )
    assert result.exit_code == 0, result.output
    artifact = resolve_catalog_prompt(
        tmp_path, "release", expected_harness="scam_agent"
    )
    assert artifact.content == live.content
    assert artifact.sha256 == live.sha256
    assert (
        artifact.source_sha256
        == hashlib.sha256((spb / "prompts/a.md").read_bytes()).hexdigest()
    )
    assert artifact.manifest_version == 1
    assert artifact.fragments == () and artifact.skills == ()
    manifest_path = spb / "build/scam_agent/a.manifest.yaml"
    manifest = yaml.safe_load(manifest_path.read_text())
    manifest["source_sha256"] = "invalid"
    manifest_path.write_text(yaml.safe_dump(manifest))
    with pytest.raises(ValueError, match="source hash"):
        resolve_catalog_prompt(tmp_path, "release", expected_harness="scam_agent")
    manifest["source_sha256"] = "0" * 64
    manifest["fragments"] = [{"alias": "body", "sha256": "not-a-hash"}]
    manifest_path.write_text(yaml.safe_dump(manifest))
    with pytest.raises(ValueError, match="input provenance"):
        resolve_catalog_prompt(tmp_path, "release", expected_harness="scam_agent")


@pytest.mark.parametrize("bad_version", [None, True, "1", 0, 2])
def test_rejects_invalid_manifest_versions(tmp_path: Path, bad_version: object) -> None:
    spb = tmp_path / ".spb"
    spb.mkdir()
    (spb / "config.yaml").write_text(
        "prompts:\n  release: {kind: artifact, prompt: .spb/a.md, "
        "manifest: .spb/a.yaml}\n"
    )
    (spb / "a.yaml").write_text(yaml.safe_dump({"manifest_version": bad_version}))
    with pytest.raises(ValueError, match="manifest version"):
        resolve_catalog_prompt(tmp_path, "release", expected_harness="scam_agent")
