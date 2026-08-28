#!/usr/bin/env python3
"""Revalidate and seal the complete JCC production evidence set."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import stat
import sys
import tarfile
import tempfile
from typing import Iterable, Mapping, Sequence

from workflow.jcc import analyze_hard_lj, analyze_molslab
from workflow.jcc.artifact_integrity import ArtifactIntegrityError, verify_sha256s


MOLSLAB_MODES = ("flexible", "off")
MOLSLAB_VARIANTS = {
    f"{system}-{soap_mode}": (system, soap_mode)
    for system in analyze_molslab.TARGETS
    for soap_mode in MOLSLAB_MODES
}
SYSTEMS = tuple(analyze_hard_lj.REFERENCES) + tuple(MOLSLAB_VARIANTS)
PRODUCTION_ENSEMBLES = 24
ENSEMBLE_COUNTS = {
    **{system: PRODUCTION_ENSEMBLES for system in analyze_hard_lj.REFERENCES},
    **{variant: PRODUCTION_ENSEMBLES for variant in MOLSLAB_VARIANTS},
}
TERMINAL_PAYLOAD = b"sealed JCC production evidence\n"


class ProductionSealError(RuntimeError):
    """The production evidence set does not satisfy its archival contract."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError as error:
        raise ProductionSealError(f"cannot hash {path}: {error}") from error
    return digest.hexdigest()


def _expected_files(systems: Sequence[str]) -> set[str]:
    result: set[str] = set()
    for system in systems:
        result.update(
            {
                f"{system}-campaign.tar.xz",
                f"{system}-campaign.tar.xz.sha256",
                f"{system}-paired.json",
            }
        )
    return result


def _load_summary(path: Path) -> dict[str, object]:
    try:
        summary = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ProductionSealError(f"cannot read summary {path}: {error}") from error
    if not isinstance(summary, dict):
        raise ProductionSealError(f"summary {path} must contain an object")
    return summary


def _positive_integer(summary: dict[str, object], key: str, path: Path) -> int:
    value = summary.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ProductionSealError(f"summary {path} has no positive {key}")
    return value


def _nonnegative_integer(summary: dict[str, object], key: str, path: Path) -> int:
    value = summary.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ProductionSealError(f"summary {path} has no nonnegative {key}")
    return value


def _verify_archive_checksum(archive: Path, checksum: Path) -> None:
    expected = f"{_sha256(archive)}  {archive.name}\n"
    try:
        observed = checksum.read_text(encoding="utf-8")
    except OSError as error:
        raise ProductionSealError(f"cannot read checksum {checksum}: {error}") from error
    if observed != expected:
        raise ProductionSealError(f"archive checksum does not match {archive}")


def _extract_validated_archive(
    archive: Path, destination: Path, archive_root: str
) -> None:
    seen: set[PurePosixPath] = set()
    try:
        bundle = tarfile.open(archive, mode="r:xz")
    except (OSError, tarfile.TarError) as error:
        raise ProductionSealError(f"cannot open archive {archive}: {error}") from error
    with bundle:
        for member in bundle.getmembers():
            relative = PurePosixPath(member.name)
            if (
                relative.is_absolute()
                or ".." in relative.parts
                or not relative.parts
                or relative.parts[0] != archive_root
                or relative in seen
            ):
                raise ProductionSealError(
                    f"archive {archive} contains unsafe member {member.name!r}"
                )
            seen.add(relative)
            if member.uid != 0 or member.gid != 0 or member.mtime != 0:
                raise ProductionSealError(
                    f"archive {archive} has non-normalized metadata for {member.name}"
                )
            if member.isdir():
                if member.mode != 0o755:
                    raise ProductionSealError(
                        f"archive {archive} has non-normalized mode for {member.name}"
                    )
                destination.joinpath(*relative.parts).mkdir(parents=True, exist_ok=True)
                continue
            if not member.isfile() or member.mode != 0o644:
                raise ProductionSealError(
                    f"archive {archive} contains unsupported member {member.name}"
                )
            target = destination.joinpath(*relative.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            source = bundle.extractfile(member)
            if source is None:
                raise ProductionSealError(
                    f"archive {archive} cannot read member {member.name}"
                )
            with source, target.open("wb") as stream:
                shutil.copyfileobj(source, stream, length=1024 * 1024)
    if PurePosixPath(archive_root) not in seen:
        raise ProductionSealError(f"archive {archive} has no {archive_root} root")


def _reanalyze(archive: Path, summary_path: Path, variant: str) -> None:
    if variant in analyze_hard_lj.REFERENCES:
        system = variant
        soap_mode = None
    else:
        try:
            system, soap_mode = MOLSLAB_VARIANTS[variant]
        except KeyError as error:
            raise ProductionSealError(
                f"unknown production system {variant}"
            ) from error
    summary = _load_summary(summary_path)
    if summary.get("system") != system:
        raise ProductionSealError(f"summary {summary_path} has the wrong system")
    if soap_mode is not None and summary.get("soap_mode") != soap_mode:
        raise ProductionSealError(f"summary {summary_path} has the wrong SOAP mode")
    draws = _positive_integer(summary, "posterior_draws", summary_path)
    seed = _nonnegative_integer(summary, "posterior_seed", summary_path)
    with tempfile.TemporaryDirectory(prefix=f"anneal-{variant}-verify-") as temporary:
        root = Path(temporary)
        _extract_validated_archive(archive, root, system)
        try:
            if system in analyze_hard_lj.REFERENCES:
                tolerance = summary.get("tolerance")
                if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)):
                    raise ProductionSealError(
                        f"summary {summary_path} has no numeric tolerance"
                    )
                regenerated = analyze_hard_lj.analyze_campaign(
                    root,
                    system,
                    tolerance=float(tolerance),
                    draws=draws,
                    seed=seed,
                )
            else:
                regenerated = analyze_molslab.analyze_campaign(
                    root,
                    system,
                    soap_mode=soap_mode,
                    draws=draws,
                    seed=seed,
                )
        except ValueError as error:
            raise ProductionSealError(
                f"raw evidence in {archive} does not revalidate: {error}"
            ) from error
    canonical_regenerated = json.dumps(
        regenerated, sort_keys=True, separators=(",", ":")
    )
    canonical_summary = json.dumps(summary, sort_keys=True, separators=(",", ":"))
    if canonical_regenerated != canonical_summary:
        raise ProductionSealError(f"summary {summary_path} does not match raw evidence")


def _validate_counts(
    summary_path: Path, system: str, expected_count: int
) -> None:
    summary = _load_summary(summary_path)
    expected = [f"{index:04d}" for index in range(expected_count)]
    if summary.get("ensemble_indices") != expected:
        raise ProductionSealError(
            f"summary {summary_path} does not contain ensemble indices {expected}"
        )
    clocks = summary.get("paired_causal_clocks")
    if not isinstance(clocks, dict) or list(clocks) != expected:
        raise ProductionSealError(
            f"summary {summary_path} does not retain every paired causal clock"
        )


def _write_seal(root: Path, expected_files: set[str]) -> tuple[Path, Path]:
    marker = root / "TERMINAL_OK"
    checksums = root / "SHA256SUMS"
    marker_temp: Path | None = None
    checksum_temp: Path | None = None
    try:
        marker_handle = tempfile.NamedTemporaryFile(
            dir=root, prefix=".TERMINAL_OK.", suffix=".tmp", delete=False
        )
        marker_temp = Path(marker_handle.name)
        with marker_handle:
            marker_handle.write(TERMINAL_PAYLOAD)

        records = []
        for name in sorted(expected_files):
            path = root / name
            records.append(f"{_sha256(path)}  ./{name}\n")
        records.append(
            f"{hashlib.sha256(TERMINAL_PAYLOAD).hexdigest()}  ./TERMINAL_OK\n"
        )
        records.sort()
        checksum_handle = tempfile.NamedTemporaryFile(
            dir=root,
            prefix=".SHA256SUMS.",
            suffix=".tmp",
            mode="w",
            encoding="utf-8",
            delete=False,
        )
        checksum_temp = Path(checksum_handle.name)
        with checksum_handle:
            checksum_handle.write("".join(records))
        marker_temp.replace(marker)
        checksum_temp.replace(checksums)
    finally:
        if marker_temp is not None:
            marker_temp.unlink(missing_ok=True)
        if checksum_temp is not None:
            checksum_temp.unlink(missing_ok=True)
    return marker, checksums


def _validate_contract(
    systems: Sequence[str], ensemble_counts: Mapping[str, int]
) -> set[str]:
    if len(set(systems)) != len(systems) or not systems:
        raise ProductionSealError("production systems must be unique and nonempty")
    unknown = sorted(set(systems) - set(SYSTEMS))
    if unknown:
        raise ProductionSealError(f"unknown production systems: {unknown}")
    for system in systems:
        count = ensemble_counts.get(system)
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise ProductionSealError(f"no positive ensemble count for {system}")
    return _expected_files(systems)


def _require_root_files(root: Path, expected_files: set[str]) -> None:
    try:
        paths = list(root.iterdir())
    except OSError as error:
        raise ProductionSealError(f"cannot enumerate production root {root}") from error
    available: set[str] = set()
    for path in paths:
        if path.is_symlink() or not stat.S_ISREG(path.stat().st_mode):
            raise ProductionSealError(f"production root contains non-file {path.name}")
        available.add(path.name)
    if available != expected_files:
        raise ProductionSealError(
            "production file set differs: "
            f"missing={sorted(expected_files - available)}, "
            f"unexpected={sorted(available - expected_files)}"
        )


def _validate_capsules(
    root: Path,
    systems: Sequence[str],
    ensemble_counts: Mapping[str, int],
) -> None:
    for system in systems:
        archive = root / f"{system}-campaign.tar.xz"
        checksum = root / f"{archive.name}.sha256"
        summary = root / f"{system}-paired.json"
        _verify_archive_checksum(archive, checksum)
        _validate_counts(summary, system, ensemble_counts[system])
        _reanalyze(archive, summary, system)


def validate_sealed_production(
    root: Path,
    *,
    systems: Sequence[str] = SYSTEMS,
    ensemble_counts: Mapping[str, int] = ENSEMBLE_COUNTS,
) -> None:
    """Verify a sealed production directory and reanalyze every capsule."""
    root = Path(root)
    expected_files = _validate_contract(systems, ensemble_counts)
    _require_root_files(root, expected_files | {"TERMINAL_OK", "SHA256SUMS"})
    marker = root / "TERMINAL_OK"
    try:
        marker_payload = marker.read_bytes()
    except OSError as error:
        raise ProductionSealError(f"cannot read terminal marker {marker}") from error
    if marker_payload != TERMINAL_PAYLOAD:
        raise ProductionSealError(f"terminal marker {marker} has the wrong content")
    try:
        verify_sha256s(root)
    except ArtifactIntegrityError as error:
        raise ProductionSealError(f"production integrity: {error}") from error
    _validate_capsules(root, systems, ensemble_counts)


def seal_production(
    root: Path,
    *,
    systems: Sequence[str] = SYSTEMS,
    ensemble_counts: Mapping[str, int] = ENSEMBLE_COUNTS,
) -> tuple[Path, Path]:
    """Reanalyze every capsule and write a closed-world terminal seal."""
    root = Path(root)
    if (root / "TERMINAL_OK").exists() or (root / "SHA256SUMS").exists():
        raise ProductionSealError(f"production evidence {root} is already sealed")
    expected_files = _validate_contract(systems, ensemble_counts)
    _require_root_files(root, expected_files)
    _validate_capsules(root, systems, ensemble_counts)
    return _write_seal(root, expected_files)


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("production_root", type=Path)
    parser.add_argument(
        "--hard-ensembles", type=int, default=PRODUCTION_ENSEMBLES
    )
    parser.add_argument(
        "--molslab-ensembles", type=int, default=PRODUCTION_ENSEMBLES
    )
    parser.add_argument(
        "--verify-sealed",
        action="store_true",
        help="verify an existing seal and reanalyze every deposited capsule",
    )
    arguments = parser.parse_args(argv)
    counts = {
        **{system: arguments.hard_ensembles for system in analyze_hard_lj.REFERENCES},
        **{
            variant: arguments.molslab_ensembles
            for variant in MOLSLAB_VARIANTS
        },
    }
    try:
        if arguments.verify_sealed:
            validate_sealed_production(
                arguments.production_root,
                ensemble_counts=counts,
            )
            outputs = (arguments.production_root,)
        else:
            outputs = seal_production(
                arguments.production_root,
                ensemble_counts=counts,
            )
    except ProductionSealError as error:
        parser.error(str(error))
    for output in outputs:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
