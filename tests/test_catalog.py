from pathlib import Path

import pytest

from spb.catalog import list_catalog


def config(root: Path, contents: str) -> None:
    (root / ".spb").mkdir(exist_ok=True)
    (root / ".spb/config.yaml").write_text(contents, encoding="utf-8")


def test_catalog_lists_without_requiring_outputs(tmp_path: Path) -> None:
    config(
        tmp_path,
        """\
support_harness: [scam]
prompts:
  release:
    kind: artifact
    prompt: .spb/build/prompt.md
    manifest: .spb/build/prompt.manifest.yaml
  live:
    kind: source
    prompt: .spb/prompts/coding.md
    harness: scam
    variables: {style: concise}
""",
    )
    entries = list_catalog(tmp_path)
    assert [entry.name for entry in entries] == ["live", "release"]
    assert entries[0].variables == (("style", "concise"),)
    assert entries[1].manifest == Path(".spb/build/prompt.manifest.yaml")
    assert not (tmp_path / ".spb/build").exists()


def test_no_catalog(tmp_path: Path) -> None:
    config(tmp_path, "version: 1\n")
    assert list_catalog(tmp_path) == ()


@pytest.mark.parametrize(
    "body",
    [
        "x: {kind: nope, prompt: x}",
        "x: {kind: artifact, prompt: ../x, manifest: x}",
        "x: {kind: artifact, prompt: /tmp/x, manifest: x}",
        "x: {kind: artifact, prompt: x, manifest: x, harness: scam}",
        "x: {kind: source, prompt: x, harness: other}",
        "Bad.Name: {kind: artifact, prompt: x, manifest: y}",
        "x: {kind: artifact, prompt: x, manifest: y}\n"
        "  x: {kind: artifact, prompt: x, manifest: y}",
    ],
)
def test_invalid_catalog(tmp_path: Path, body: str) -> None:
    config(tmp_path, f"support_harness: [scam]\nprompts:\n  {body}\n")
    with pytest.raises(ValueError):
        list_catalog(tmp_path)


def test_symlink_escape(tmp_path: Path) -> None:
    (tmp_path / "escape").symlink_to(tmp_path.parent, target_is_directory=True)
    config(tmp_path, "prompts:\n  x: {kind: artifact, prompt: escape/a, manifest: b}\n")
    with pytest.raises(ValueError, match="outside"):
        list_catalog(tmp_path)
