#!/usr/bin/env python3
"""Finalize and validate one generated census-calibration pool."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from workflow.jcc.calibrate_census import run_config
from workflow.jcc.read_census_radius import validated_radius


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    if len(sys.argv) != 3:
        raise SystemExit("usage: qualify_census_calibration.py REPRO_ROOT LJ_SIZE")
    root = Path(sys.argv[1]).resolve()
    size = int(sys.argv[2])
    pairs = root / f"development/jcc/census_pairs/lj{size}.jsonl"
    signature = root / f"development/jcc/signatures/lj{size}.json"
    output = root / f"results_jcc/calibration/lj{size}.json"
    config = root / f"config/jcc/census_calibration_lj{size}.json"
    relative_pairs = f"../../development/jcc/census_pairs/lj{size}.jsonl"
    relative_signature = f"../../development/jcc/signatures/lj{size}.json"
    relative_output = f"../../results_jcc/calibration/lj{size}.json"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "quantile": 0.99,
                "quantile_method": "nearest-rank-v1",
                "minimum_pairs": 100,
                "systems": [
                    {
                        "name": f"lj{size}",
                        "signature_manifest": relative_signature,
                        "input": relative_pairs,
                        "output": relative_output,
                    }
                ],
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    written = run_config(config)
    if [path.resolve() for path in written] != [output]:
        raise SystemExit(f"unexpected calibration outputs: {written}")
    artifact = json.loads(output.read_text(encoding="utf-8"))
    radius = validated_radius(artifact)
    if artifact["system"] != f"lj{size}":
        raise SystemExit("finalized calibration names the wrong system")
    if artifact["sample_count"] != 100 or len(artifact["pairs"]) != 100:
        raise SystemExit("qualification requires exactly 100 validated pairs")
    manifest = json.loads(signature.read_text(encoding="utf-8"))
    if manifest.get("source_policy") != "seeded-random-cluster-quench-v1":
        raise SystemExit("signature does not declare target-blind sources")
    print(f"CALIBRATION_QUALIFIED lj{size} radius={radius:.17e}")
    for path in (pairs, signature, config, output):
        print(f"{sha256(path)}  {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
