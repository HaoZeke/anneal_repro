"""Hits, walls, and the paired wall interval for independent water runs.

water_campaign independent is one anneal search per seed, seeds 0 through
95, and one CREST run per index. Pair run i with run i. Wilson intervals
use all 96 trials. The bootstrap draws one of those 96 differences per
replicate: Python random.Random(20261026), 100000 replicates, the
even-count median, Hyndman-Fan type 7. The v7 repeated windows are a
legacy check and are not this sample.
"""

from __future__ import annotations

import argparse
import json
from decimal import Decimal
from pathlib import Path

from workflow.scripts.cells import shared_hardware_payload
from workflow.scripts.water_v7_summary import (
    WILSON_Z,
    _bootstrap,
    even_median_decimal,
    wilson,
)

GATE = "0.784112"
START = "faaba2431950230f1c57c5bfed88889e2636ed05d5f8cd1ad142ccec8838c99a"
BOOTSTRAP_SEED = 20261026
REPLICATES = 100000


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _rows(root: Path, arm: str, count: int) -> list[dict]:
    rows = []
    for seed in range(count):
        path = root / arm / f"ensemble-{seed:04d}" / "status.json"
        row = _load(path)
        if int(row["seed"]) != seed:
            raise SystemExit(f"{path} seed is {row['seed']}")
        if row.get("window") != "independent" or row.get("arm") != arm:
            raise SystemExit(f"{path} window/arm is {row.get('window')}/{row.get('arm')}")
        if int(row["budget"]) != 4000:
            raise SystemExit(f"{path} budget is {row['budget']}")
        rows.append(row)
    return rows


def _round6(value: float) -> float:
    return float(f"{value:.6f}")


def summarize(root: Path, count: int = 96) -> dict:
    if count != 96:
        raise SystemExit(f"independent campaign is 96 runs, got {count}")
    anneal = _rows(root, "anneal", count)
    crest = _rows(root, "crest", count)
    starts = set()
    hardware = set()
    gates = set()
    anneal_binaries = set()
    crest_binaries = set()
    for row in anneal:
        if row.get("external_polish") not in {"", "none"}:
            raise SystemExit(f"seed {row['seed']} polished")
        starts.add(row["start_sha256"])
        hardware.add(row["hardware_sha256"])
        gates.add(row["isomer_gate_A"])
        anneal_binaries.add(row["binary_sha256"])
    for row in crest:
        if row.get("engrad_cap_reached") is not True:
            raise SystemExit(f"CREST run {row['seed']} did not reach the engrad cap")
        starts.add(row["start_sha256"])
        hardware.add(row["hardware_sha256"])
        gates.add(row["isomer_gate_A"])
        crest_binaries.add(row["binary_sha256"])
        anneal_binaries.add(row["classifier_sha256"])
    if starts != {START}:
        raise SystemExit(f"start diverged: {starts}")
    if gates != {GATE}:
        raise SystemExit(f"gate diverged: {gates}")
    if len(hardware) != 1:
        raise SystemExit(f"hardware diverged: {hardware}")
    if len(anneal_binaries) != 1:
        raise SystemExit(f"anneal binaries diverged: {anneal_binaries}")
    if len(crest_binaries) != 1:
        raise SystemExit(f"crest binaries diverged: {crest_binaries}")
    anneal_hits = sum(1 for row in anneal if row["hit"] is True)
    crest_hits = sum(1 for row in crest if row["hit"] is True)
    anneal_walls = [Decimal(row["wall_seconds"]) for row in anneal]
    crest_walls = [Decimal(row["wall_seconds"]) for row in crest]
    differences = [left - right for left, right in zip(anneal_walls, crest_walls)]
    floats = [float(value) for value in differences]
    low, high, nonnegative = _bootstrap([[value] for value in floats], BOOTSTRAP_SEED)
    anneal_low, anneal_high = wilson(anneal_hits, count, WILSON_Z)
    crest_low, crest_high = wilson(crest_hits, count, WILSON_Z)
    return {
        "anneal_binary_sha256": anneal_binaries.pop(),
        "anneal_commit": "36086e988c5a71c156ffcbde152bf321a6f5ef25",
        "anneal_hits": anneal_hits,
        "anneal_median_wall_s": format(even_median_decimal(anneal_walls), "f"),
        "anneal_seeds": f"0-{count - 1}",
        "anneal_wilson_95": [anneal_low, anneal_high],
        "campaign": "independent",
        "crest_binary_sha256": crest_binaries.pop(),
        "crest_command": "crest water.xyz -T 1",
        "crest_hits": crest_hits,
        "crest_median_wall_s": format(even_median_decimal(crest_walls), "f"),
        "crest_wilson_95": [crest_low, crest_high],
        "environment": "new",
        "hardware_sha256": hardware.pop(),
        "isomer_gate_A": GATE,
        "isomer_gate_reason": (
            "half the minimum inter-reference IRA RMSD of the GFN2 "
            "relaxations on this tblite"
        ),
        "legacy_campaign": "v7",
        "n": count,
        "paired_median_s": format(even_median_decimal(differences), "f"),
        "paired_nonnegative_replicates": nonnegative,
        "paired_wall_ci95": [low, high],
        "paired_wall_ci95_6": [_round6(low), _round6(high)],
        "pairing": "run i with run i",
        "replicates": REPLICATES,
        "bootstrap_seed": BOOTSTRAP_SEED,
        "role": "paper",
        "scored_start": "absent; v7 e03358dd cannot be recovered",
        "scored_start_sha256": "e03358ddb1c1f063a7f659ca78cbe62150775442aae2c5de2e757fdb41dcd647",
        "start_sha256": START,
        "status": "produced-by-rule",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--hardware", type=Path, required=True)
    parser.add_argument("--count", type=int, default=96)
    args = parser.parse_args()
    payload, digest = shared_hardware_payload()
    report = summarize(args.root, args.count)
    if report["hardware_sha256"] != digest:
        raise SystemExit("status hardware digest disagrees with this machine")
    args.hardware.parent.mkdir(parents=True, exist_ok=True)
    args.hardware.write_text(payload, encoding="utf-8")
    args.summary.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(args.summary.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
