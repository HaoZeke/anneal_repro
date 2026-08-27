"""Closed-world SHA-256 verification for terminal JCC ensemble artifacts."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path, PurePosixPath


RECORD = re.compile(r"^([0-9a-f]{64}) ([ *])(.+)$")


class ArtifactIntegrityError(ValueError):
    """A terminal ensemble does not match its SHA256SUMS seal."""


def _digest(path: Path) -> str:
    sha256 = hashlib.sha256()
    try:
        with path.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                sha256.update(chunk)
    except OSError as error:
        raise ArtifactIntegrityError(f"cannot hash {path}: {error}") from error
    return sha256.hexdigest()


def verify_declared_sha256(path: Path, expected: str, field: str) -> None:
    """Require one artifact to match a separately declared SHA-256 digest."""
    if re.fullmatch(r"[0-9a-f]{64}", expected) is None:
        raise ArtifactIntegrityError(f"{field} is not a valid SHA-256 digest")
    try:
        observed = _digest(Path(path))
    except ArtifactIntegrityError as error:
        raise ArtifactIntegrityError(
            f"cannot verify {field} artifact {path}: {error}"
        ) from error
    if observed != expected:
        raise ArtifactIntegrityError(
            f"{field} mismatch for {path}: expected {expected}, got {observed}"
        )


def _safe_relative(raw: str, manifest: Path, manifest_name: str) -> PurePosixPath:
    if raw.startswith("./"):
        raw = raw[2:]
    relative = PurePosixPath(raw)
    if (
        not raw
        or relative.is_absolute()
        or ".." in relative.parts
        or relative == PurePosixPath(manifest_name)
    ):
        raise ArtifactIntegrityError(
            f"checksum manifest {manifest} contains unsafe path {raw!r}"
        )
    return relative


def verify_sha256s(root: Path, manifest_name: str = "SHA256SUMS") -> None:
    """Require ``root`` to match its complete checksum manifest."""
    root = Path(root)
    manifest = root / manifest_name
    try:
        lines = manifest.read_text().splitlines()
    except OSError as error:
        raise ArtifactIntegrityError(
            f"cannot read checksum manifest {manifest}: {error}"
        ) from error
    if not lines:
        raise ArtifactIntegrityError(f"checksum manifest {manifest} is empty")

    expected: dict[PurePosixPath, str] = {}
    for number, line in enumerate(lines, 1):
        match = RECORD.fullmatch(line)
        if match is None:
            raise ArtifactIntegrityError(
                f"checksum manifest {manifest} has malformed line {number}"
            )
        digest, _mode, raw = match.groups()
        relative = _safe_relative(raw, manifest, manifest_name)
        if relative in expected:
            raise ArtifactIntegrityError(
                f"checksum manifest {manifest} repeats {relative.as_posix()}"
            )
        expected[relative] = digest

    actual: set[PurePosixPath] = set()
    try:
        entries = sorted(root.rglob("*"))
    except OSError as error:
        raise ArtifactIntegrityError(
            f"cannot enumerate ensemble {root}: {error}"
        ) from error
    for path in entries:
        relative = PurePosixPath(path.relative_to(root).as_posix())
        if path.is_symlink():
            raise ArtifactIntegrityError(f"ensemble {root} contains symlink {relative}")
        if path.is_file() and relative != PurePosixPath(manifest_name):
            actual.add(relative)

    if set(expected) != actual:
        missing = sorted(path.as_posix() for path in expected.keys() - actual)
        unlisted = sorted(path.as_posix() for path in actual - expected.keys())
        raise ArtifactIntegrityError(
            f"checksum file set differs below {root}: "
            f"missing={missing}, unlisted={unlisted}"
        )
    for relative, expected_digest in expected.items():
        path = root.joinpath(*relative.parts)
        observed = _digest(path)
        if observed != expected_digest:
            raise ArtifactIntegrityError(
                f"digest mismatch for {path}: expected {expected_digest}, got {observed}"
            )
