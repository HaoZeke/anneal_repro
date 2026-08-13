import hashlib
from pathlib import Path

import pytest

from workflow.jcc.artifact_integrity import ArtifactIntegrityError, verify_sha256s


def _seal(root: Path) -> None:
    records = []
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.name != "SHA256SUMS":
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            records.append(f"{digest}  ./{path.relative_to(root).as_posix()}\n")
    (root / "SHA256SUMS").write_text("".join(records))


def test_sha256_manifest_closes_over_every_regular_file(tmp_path: Path) -> None:
    (tmp_path / "traces").mkdir()
    (tmp_path / "TERMINAL_OK").touch()
    (tmp_path / "run.manifest").write_text("source_commit=abc\n")
    (tmp_path / "traces/replica-0.jsonl").write_text("{}\n")
    _seal(tmp_path)

    verify_sha256s(tmp_path)


def test_sha256_manifest_rejects_modified_and_unlisted_files(tmp_path: Path) -> None:
    (tmp_path / "TERMINAL_OK").touch()
    (tmp_path / "run.manifest").write_text("arm=shared\n")
    _seal(tmp_path)
    (tmp_path / "run.manifest").write_text("arm=control\n")

    with pytest.raises(ArtifactIntegrityError, match="digest mismatch"):
        verify_sha256s(tmp_path)

    (tmp_path / "run.manifest").write_text("arm=shared\n")
    (tmp_path / "unlisted.txt").write_text("not sealed\n")
    with pytest.raises(ArtifactIntegrityError, match="file set"):
        verify_sha256s(tmp_path)


def test_sha256_manifest_rejects_unsafe_paths(tmp_path: Path) -> None:
    (tmp_path / "TERMINAL_OK").touch()
    digest = hashlib.sha256(b"escape\n").hexdigest()
    (tmp_path / "SHA256SUMS").write_text(f"{digest}  ../escape.txt\n")

    with pytest.raises(ArtifactIntegrityError, match="unsafe path"):
        verify_sha256s(tmp_path)
