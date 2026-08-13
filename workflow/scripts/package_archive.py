#!/usr/bin/env python3
"""Create a deterministic deposit archive from an annotated release tag."""

from __future__ import annotations

import argparse
import hashlib
import lzma
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


SEMVER_TAG = re.compile(
    r"^v(?:0|[1-9][0-9]*)\."
    r"(?:0|[1-9][0-9]*)\."
    r"(?:0|[1-9][0-9]*)"
    r"(?:-[0-9A-Za-z]+(?:[.-][0-9A-Za-z]+)*)?"
    r"(?:\+[0-9A-Za-z]+(?:[.-][0-9A-Za-z]+)*)?$"
)


class PackageError(RuntimeError):
    """A release invariant required for packaging is not satisfied."""


def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        check=False,
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip()
        raise PackageError(detail or f"git {' '.join(args)} failed")
    return result.stdout.strip()


def _validate_release(tag: str) -> None:
    try:
        object_type = _git("cat-file", "-t", tag)
    except PackageError as error:
        raise PackageError(f"{tag!r} is not an annotated tag: {error}") from error
    if object_type != "tag":
        raise PackageError(f"{tag!r} is not an annotated tag")
    if SEMVER_TAG.fullmatch(tag) is None:
        raise PackageError(f"{tag!r} is not a semantic-version tag such as v1.2.3")

    head = _git("rev-parse", "HEAD")
    tagged_commit = _git("rev-parse", f"{tag}^{{commit}}")
    if tagged_commit != head:
        raise PackageError(f"tag {tag!r} does not identify HEAD")

    dirty = _git("status", "--porcelain=v1", "--untracked-files=all")
    if dirty:
        raise PackageError("working tree is not clean")


def _write_archive(tag: str, destination: Path) -> None:
    prefix = f"anneal_repro-{tag}/"
    process = subprocess.Popen(
        ["git", "archive", "--format=tar", f"--prefix={prefix}", tag],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert process.stdout is not None
    assert process.stderr is not None
    with lzma.open(destination, mode="wb", format=lzma.FORMAT_XZ, preset=9) as stream:
        shutil.copyfileobj(process.stdout, stream, length=1024 * 1024)
    stderr = process.stderr.read().decode("utf-8", errors="replace").strip()
    returncode = process.wait()
    if returncode != 0:
        raise PackageError(stderr or "git archive failed")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def package(tag: str, output_dir: Path) -> tuple[Path, Path]:
    _validate_release(tag)
    output_dir.mkdir(parents=True, exist_ok=True)
    archive = output_dir / f"anneal_repro-{tag}.tar.xz"
    checksum = archive.with_name(f"{archive.name}.sha256")
    occupied = [path for path in (archive, checksum) if path.exists()]
    if occupied:
        names = ", ".join(path.name for path in occupied)
        raise PackageError(f"refusing to overwrite existing output: {names}")

    archive_fd, archive_temp_name = tempfile.mkstemp(
        dir=output_dir, prefix=f".{archive.name}.", suffix=".tmp"
    )
    os.close(archive_fd)
    archive_temp = Path(archive_temp_name)
    checksum_temp: Path | None = None
    try:
        _write_archive(tag, archive_temp)
        digest = _sha256(archive_temp)
        checksum_fd, checksum_temp_name = tempfile.mkstemp(
            dir=output_dir, prefix=f".{checksum.name}.", suffix=".tmp"
        )
        checksum_temp = Path(checksum_temp_name)
        with os.fdopen(checksum_fd, "w", encoding="utf-8") as stream:
            stream.write(f"{digest}  {archive.name}\n")
        archive_temp.replace(archive)
        checksum_temp.replace(checksum)
    finally:
        archive_temp.unlink(missing_ok=True)
        if checksum_temp is not None:
            checksum_temp.unlink(missing_ok=True)
    return archive, checksum


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True, help="annotated vMAJOR.MINOR.PATCH tag")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("dist"),
        help="directory receiving the archive and checksum (default: dist)",
    )
    return parser


def main() -> int:
    args = _parser().parse_args()
    try:
        archive, checksum = package(args.tag, args.output_dir)
    except PackageError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(archive)
    print(checksum)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
