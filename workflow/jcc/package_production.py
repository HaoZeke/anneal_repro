#!/usr/bin/env python3
"""Package the sealed JCC production set as one deposit artifact."""

from __future__ import annotations

import argparse
import hashlib
import lzma
import os
from pathlib import Path
import stat
import sys
import tarfile
import tempfile
from typing import Iterable, Mapping, Sequence

from workflow.jcc.artifact_integrity import ArtifactIntegrityError, verify_sha256s
from workflow.jcc.finalize_production import (
    ENSEMBLE_COUNTS,
    SYSTEMS,
    TERMINAL_PAYLOAD,
    ProductionSealError,
    validate_sealed_production,
)


class ProductionPackageError(RuntimeError):
    """The sealed production set cannot be packaged for deposit."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError as error:
        raise ProductionPackageError(f"cannot hash {path}: {error}") from error
    return digest.hexdigest()


def _validated_entries(
    root: Path,
    systems: Sequence[str],
    ensemble_counts: Mapping[str, int],
) -> list[tuple[Path, str]]:
    validate_sealed_production(
        root,
        systems=systems,
        ensemble_counts=ensemble_counts,
    )
    marker = root / "TERMINAL_OK"
    try:
        payload = marker.read_bytes()
    except OSError as error:
        raise ProductionPackageError(f"cannot read terminal marker {marker}") from error
    if payload != TERMINAL_PAYLOAD:
        raise ProductionPackageError(f"terminal marker {marker} has the wrong content")
    try:
        verify_sha256s(root)
    except ArtifactIntegrityError as error:
        raise ProductionPackageError(str(error)) from error

    entries: list[tuple[Path, str]] = [(root, "anneal-jcc-production")]
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ProductionPackageError(f"production set contains symlink {path}")
        try:
            mode = path.stat().st_mode
        except OSError as error:
            raise ProductionPackageError(f"cannot inspect {path}") from error
        if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
            raise ProductionPackageError(f"production artifact is unsupported: {path}")
        relative = path.relative_to(root).as_posix()
        entries.append((path, f"anneal-jcc-production/{relative}"))
    return entries


def _write_archive(entries: list[tuple[Path, str]], destination: Path) -> None:
    with lzma.open(destination, mode="wb", format=lzma.FORMAT_XZ, preset=9) as xz:
        with tarfile.open(fileobj=xz, mode="w|", format=tarfile.PAX_FORMAT) as bundle:
            for path, name in entries:
                source = path.stat()
                info = tarfile.TarInfo(name)
                info.uid = 0
                info.gid = 0
                info.uname = ""
                info.gname = ""
                info.mtime = 0
                if path.is_dir():
                    info.type = tarfile.DIRTYPE
                    info.mode = 0o755
                    info.size = 0
                    bundle.addfile(info)
                else:
                    info.type = tarfile.REGTYPE
                    info.mode = 0o644
                    info.size = source.st_size
                    with path.open("rb") as stream:
                        bundle.addfile(info, stream)


def package_production(
    root: Path,
    output_dir: Path,
    *,
    systems: Sequence[str] = SYSTEMS,
    ensemble_counts: Mapping[str, int] = ENSEMBLE_COUNTS,
) -> tuple[Path, Path]:
    """Verify and package a sealed production directory deterministically."""
    root = Path(root)
    output_dir = Path(output_dir)
    archive = output_dir / "anneal-jcc-production.tar.xz"
    checksum = output_dir / f"{archive.name}.sha256"
    occupied = [path for path in (archive, checksum) if path.exists()]
    if occupied:
        names = ", ".join(path.name for path in occupied)
        raise ProductionPackageError(f"refusing to overwrite existing output: {names}")
    entries = _validated_entries(root, systems, ensemble_counts)
    output_dir.mkdir(parents=True, exist_ok=True)
    archive_temp: Path | None = None
    checksum_temp: Path | None = None
    try:
        archive_fd, archive_name = tempfile.mkstemp(
            dir=output_dir, prefix=f".{archive.name}.", suffix=".tmp"
        )
        os.close(archive_fd)
        archive_temp = Path(archive_name)
        _write_archive(entries, archive_temp)

        checksum_fd, checksum_name = tempfile.mkstemp(
            dir=output_dir, prefix=f".{checksum.name}.", suffix=".tmp"
        )
        checksum_temp = Path(checksum_name)
        with os.fdopen(checksum_fd, "w", encoding="utf-8") as stream:
            stream.write(f"{_sha256(archive_temp)}  {archive.name}\n")
        archive_temp.replace(archive)
        checksum_temp.replace(checksum)
    finally:
        if archive_temp is not None:
            archive_temp.unlink(missing_ok=True)
        if checksum_temp is not None:
            checksum_temp.unlink(missing_ok=True)
    return archive, checksum


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("production_root", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    arguments = parser.parse_args(argv)
    try:
        outputs = package_production(arguments.production_root, arguments.output_dir)
    except (ProductionPackageError, ProductionSealError) as error:
        parser.error(str(error))
    for output in outputs:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
