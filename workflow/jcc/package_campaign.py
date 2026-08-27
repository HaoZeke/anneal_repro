#!/usr/bin/env python3
"""Validate and package one sealed JCC production campaign system."""

from __future__ import annotations

import argparse
import hashlib
import json
import lzma
import os
from pathlib import Path
import stat
import sys
import tarfile
import tempfile
from typing import Iterable

from workflow.jcc import analyze_hard_lj, analyze_molslab


class CampaignPackageError(RuntimeError):
    """A campaign cannot be represented as a validated evidence package."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _analyze(
    campaign_root: Path,
    system: str,
    *,
    soap_mode: str | None,
    draws: int,
    seed: int,
    tolerance: float,
) -> dict[str, object]:
    try:
        if system in analyze_hard_lj.REFERENCES:
            if soap_mode is not None:
                raise CampaignPackageError(
                    "SOAP mode applies only to molecular/slab campaigns"
                )
            return analyze_hard_lj.analyze_campaign(
                campaign_root,
                system,
                tolerance=tolerance,
                draws=draws,
                seed=seed,
            )
        if system in analyze_molslab.TARGETS:
            if soap_mode is None:
                raise CampaignPackageError(
                    "molecular/slab campaigns require a SOAP mode"
                )
            return analyze_molslab.analyze_campaign(
                campaign_root,
                system,
                soap_mode=soap_mode,
                draws=draws,
                seed=seed,
            )
    except ValueError as error:
        raise CampaignPackageError(str(error)) from error
    raise CampaignPackageError(f"unknown campaign system {system!r}")


def _validated_entries(
    campaign_root: Path,
    system: str,
    indices: list[str],
    *,
    soap_mode: str | None,
) -> list[tuple[Path, str]]:
    entries: dict[str, Path] = {}

    def add(path: Path, relative: str) -> None:
        if path.is_symlink():
            raise CampaignPackageError(f"validated campaign contains symlink {path}")
        try:
            mode = path.stat().st_mode
        except OSError as error:
            raise CampaignPackageError(f"cannot inspect campaign artifact {path}") from error
        if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
            raise CampaignPackageError(f"campaign artifact is not a file or directory: {path}")
        entries[relative] = path

    system_root = campaign_root / system
    add(system_root, system)
    for arm in ("control", "shared"):
        arm_root = system_root / arm
        add(arm_root, f"{system}/{arm}")
        for index in indices:
            if soap_mode is None:
                ensemble_name = f"{system}-{arm}-{index}"
            else:
                ensemble_name = f"{system}-{soap_mode}-{arm}-{index}"
            ensemble = arm_root / ensemble_name
            if not ensemble.is_dir():
                raise CampaignPackageError(f"validated ensemble disappeared: {ensemble}")
            add(ensemble, f"{system}/{arm}/{ensemble.name}")
            for path in sorted(ensemble.rglob("*")):
                relative = path.relative_to(campaign_root).as_posix()
                add(path, relative)
    return [(path, relative) for relative, path in sorted(entries.items())]


def _write_tar_xz(entries: list[tuple[Path, str]], destination: Path) -> None:
    with lzma.open(destination, mode="wb", format=lzma.FORMAT_XZ, preset=9) as xz:
        with tarfile.open(fileobj=xz, mode="w|", format=tarfile.PAX_FORMAT) as bundle:
            for path, relative in entries:
                source = path.stat()
                info = tarfile.TarInfo(relative)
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


def package_campaign(
    campaign_root: Path,
    system: str,
    output_dir: Path,
    *,
    soap_mode: str | None = None,
    tolerance: float = 1e-4,
    draws: int = 100_000,
    seed: int = 0,
) -> tuple[Path, Path, Path]:
    """Write a deterministic raw-evidence archive, analysis, and checksum."""
    campaign_root = Path(campaign_root)
    output_dir = Path(output_dir)
    label = f"{system}-{soap_mode}" if soap_mode is not None else system
    archive = output_dir / f"{label}-campaign.tar.xz"
    summary_path = output_dir / f"{label}-paired.json"
    checksum = output_dir / f"{archive.name}.sha256"
    occupied = [path for path in (archive, summary_path, checksum) if path.exists()]
    if occupied:
        names = ", ".join(path.name for path in occupied)
        raise CampaignPackageError(f"refusing to overwrite existing output: {names}")

    summary = _analyze(
        campaign_root,
        system,
        soap_mode=soap_mode,
        draws=draws,
        seed=seed,
        tolerance=tolerance,
    )
    indices = summary.get("ensemble_indices")
    if not isinstance(indices, list) or not all(isinstance(item, str) for item in indices):
        raise CampaignPackageError("campaign analysis has invalid ensemble indices")
    entries = _validated_entries(
        campaign_root, system, indices, soap_mode=soap_mode
    )
    payload = json.dumps(summary, indent=2, sort_keys=True) + "\n"

    output_dir.mkdir(parents=True, exist_ok=True)
    temporary: list[Path] = []
    try:
        archive_fd, archive_name = tempfile.mkstemp(
            dir=output_dir, prefix=f".{archive.name}.", suffix=".tmp"
        )
        os.close(archive_fd)
        archive_temp = Path(archive_name)
        temporary.append(archive_temp)
        _write_tar_xz(entries, archive_temp)

        summary_fd, summary_name = tempfile.mkstemp(
            dir=output_dir, prefix=f".{summary_path.name}.", suffix=".tmp"
        )
        summary_temp = Path(summary_name)
        temporary.append(summary_temp)
        with os.fdopen(summary_fd, "w", encoding="utf-8") as stream:
            stream.write(payload)

        checksum_fd, checksum_name = tempfile.mkstemp(
            dir=output_dir, prefix=f".{checksum.name}.", suffix=".tmp"
        )
        checksum_temp = Path(checksum_name)
        temporary.append(checksum_temp)
        with os.fdopen(checksum_fd, "w", encoding="utf-8") as stream:
            stream.write(f"{_sha256(archive_temp)}  {archive.name}\n")

        archive_temp.replace(archive)
        summary_temp.replace(summary_path)
        checksum_temp.replace(checksum)
    finally:
        for path in temporary:
            path.unlink(missing_ok=True)
    return archive, summary_path, checksum


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign_root", type=Path)
    parser.add_argument("system")
    parser.add_argument("--soap-mode", choices=analyze_molslab.SOAP_MODES)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--tolerance", type=float, default=1e-4)
    parser.add_argument("--draws", type=int, default=100_000)
    parser.add_argument("--seed", type=int, default=0)
    arguments = parser.parse_args(argv)
    try:
        outputs = package_campaign(
            arguments.campaign_root,
            arguments.system,
            arguments.output_dir,
            soap_mode=arguments.soap_mode,
            tolerance=arguments.tolerance,
            draws=arguments.draws,
            seed=arguments.seed,
        )
    except CampaignPackageError as error:
        parser.error(str(error))
    for output in outputs:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
