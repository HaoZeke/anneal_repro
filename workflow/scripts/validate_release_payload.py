#!/usr/bin/env python3
"""Validate the tracked scientific evidence required by a release archive."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from workflow.jcc.artifact_integrity import (
    ArtifactIntegrityError,
    verify_sha256s,
)


SOTA_FIELDS = [
    "problem",
    "dim",
    "method",
    "seed",
    "initial",
    "best",
    "evals",
    "objective_evals",
    "grad_evals",
    "status",
]
SOTA_ARTIFACTS = {
    "README.org",
    "PROVENANCE.txt",
    "sota_full.csv",
    "sota_table.csv",
    "sota_table.org",
    "sota_table.tex",
    "sota_summary.txt",
    "figures/cutest_performance_profile.png",
    "figures/cutest_data_profile.png",
    "figures/cutest_pareto.png",
}
JCC_SYSTEMS = ("lj75", "lj98", "lj102", "lj104")


class ReleasePayloadError(RuntimeError):
    """The tracked evidence does not satisfy a release invariant."""


def _read_yaml(path: Path) -> dict[str, object]:
    with path.open(encoding="utf-8") as stream:
        data = yaml.safe_load(stream)
    if not isinstance(data, dict):
        raise ReleasePayloadError(f"{path} must contain a mapping")
    return data


def _validate_sota(root: Path) -> tuple[int, int, int, int]:
    evidence = root / "results_split"
    try:
        verify_sha256s(evidence, manifest_name="MANIFEST.txt")
    except ArtifactIntegrityError as error:
        raise ReleasePayloadError(f"results_split integrity: {error}") from error

    available = {
        path.relative_to(evidence).as_posix()
        for path in evidence.rglob("*")
        if path.is_file()
    }
    missing_artifacts = sorted(SOTA_ARTIFACTS - available)
    if missing_artifacts:
        raise ReleasePayloadError(
            f"results_split is missing required artifacts: {missing_artifacts}"
        )

    config = _read_yaml(root / "config" / "config.yaml")
    manifest_path = root / str(config["sota_manifest"])
    with manifest_path.open(newline="", encoding="utf-8") as stream:
        problems = [row["problem"] for row in csv.DictReader(stream)][
            : int(config["sota_max_problems"])
        ]
    methods = [
        method.strip()
        for method in str(config["sota_methods"]).split(",")
        if method.strip()
    ]
    seeds = int(config["sota_seeds"])
    if not problems or len(problems) != len(set(problems)):
        raise ReleasePayloadError("SOTA problem population is empty or duplicated")
    if not methods or len(methods) != len(set(methods)):
        raise ReleasePayloadError("SOTA method population is empty or duplicated")
    if seeds < 1:
        raise ReleasePayloadError("SOTA seed count must be positive")

    matrix_path = evidence / "sota_full.csv"
    with matrix_path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != SOTA_FIELDS:
            raise ReleasePayloadError(
                f"sota_full.csv has unexpected fields: {reader.fieldnames}"
            )
        rows = list(reader)
    keys = [(row["problem"], row["method"], row["seed"]) for row in rows]
    if len(keys) != len(set(keys)):
        raise ReleasePayloadError("sota_full.csv contains duplicate cells")
    expected = {
        (problem, method, str(seed))
        for problem in problems
        for seed in range(seeds)
        for method in methods
    }
    actual = set(keys)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise ReleasePayloadError(
            "sota_full.csv is not the declared Cartesian matrix: "
            f"{len(missing)} missing, {len(extra)} extra; "
            f"missing sample={missing[:3]}, extra sample={extra[:3]}"
        )
    return len(rows), len(problems), seeds, len(methods)


def _validate_jcc_calibration(root: Path) -> int:
    calibration = root / "results_jcc" / "calibration"
    if not (calibration / "TERMINAL_OK").is_file():
        raise ReleasePayloadError("JCC calibration has no TERMINAL_OK seal")
    try:
        verify_sha256s(calibration)
    except ArtifactIntegrityError as error:
        raise ReleasePayloadError(f"JCC calibration integrity: {error}") from error

    for system in JCC_SYSTEMS:
        artifact = calibration / f"{system}.json"
        if not artifact.is_file():
            raise ReleasePayloadError(f"JCC calibration is missing {artifact.name}")
        data = json.loads(artifact.read_text(encoding="utf-8"))
        if data.get("artifact_schema_version") != 1:
            raise ReleasePayloadError(f"{artifact.name} has an unknown schema")
        radius = data.get("census_radius")
        if not isinstance(radius, (int, float)) or radius <= 0:
            raise ReleasePayloadError(f"{artifact.name} has no positive census radius")
    return len(JCC_SYSTEMS)


def validate(root: Path) -> tuple[tuple[int, int, int, int], int]:
    root = root.resolve()
    return _validate_sota(root), _validate_jcc_calibration(root)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    return parser


def main() -> int:
    args = _parser().parse_args()
    try:
        sota, systems = validate(args.root)
    except (KeyError, OSError, ValueError, ReleasePayloadError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    rows, problems, seeds, methods = sota
    print(
        f"verified {rows} SOTA cells "
        f"({problems} problems x {seeds} seeds x {methods} methods)"
    )
    print(f"verified sealed JCC calibration ({systems} systems)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
