#!/usr/bin/env python3
"""Print one validated census radius for an Elja search submission."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Mapping


def _digest(value: Any, name: str) -> None:
    if not isinstance(value, str) or len(value) != 64:
        raise ValueError(f"{name} must contain 64 hexadecimal digits")
    try:
        bytes.fromhex(value)
    except ValueError as error:
        raise ValueError(f"{name} must be hexadecimal") from error


def validated_radius(artifact: Mapping[str, Any]) -> float:
    """Return a radius only from a complete production calibration artifact."""
    if artifact.get("artifact_schema_version") != 1:
        raise ValueError("artifact schema version must equal one")
    if artifact.get("quantile") != 0.99:
        raise ValueError("calibration quantile must equal 0.99")
    if artifact.get("quantile_method") != "nearest-rank-v1":
        raise ValueError("calibration quantile method must be nearest-rank-v1")
    if artifact.get("source_policy") != "seeded-random-cluster-quench-v1":
        raise ValueError(
            "calibration source policy must be seeded-random-cluster-quench-v1"
        )
    sample_count = artifact.get("sample_count")
    if isinstance(sample_count, bool) or not isinstance(sample_count, int) or sample_count < 100:
        raise ValueError("calibration sample count must be at least 100")
    pairs = artifact.get("pairs")
    if not isinstance(pairs, list) or len(pairs) != sample_count:
        raise ValueError("calibration pair count does not match the sample count")
    _digest(artifact.get("signature_digest"), "signature digest")
    _digest(artifact.get("source_sha256"), "source digest")
    radius = artifact.get("census_radius")
    if (
        isinstance(radius, bool)
        or not isinstance(radius, (int, float))
        or not math.isfinite(float(radius))
        or float(radius) <= 0.0
    ):
        raise ValueError("census radius must be finite and positive")
    return float(radius)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    arguments = parser.parse_args()
    try:
        with arguments.artifact.open(encoding="utf-8") as stream:
            artifact = json.load(stream)
        if not isinstance(artifact, dict):
            raise ValueError("calibration artifact must be a JSON object")
        radius = validated_radius(artifact)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        parser.error(str(error))
    print(f"{radius:.17e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
