"""Hits, walls, and the paired wall interval for one water window.

Both arms are the new environment. The paired interval is the v7 primary
bootstrap on this window's 32 differences: anneal wall_seconds minus the
CREST process wall, Python random.Random, one draw per pair, 100000
replicates, Hyndman-Fan type 7.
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


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _rows(root: Path, arm: str) -> list[dict]:
    rows = []
    for seed in range(32):
        path = root / arm / f"ensemble-{seed:04d}" / "status.json"
        row = _load(path)
        if int(row["seed"]) != seed:
            raise SystemExit(f"{path} seed is {row['seed']}")
        rows.append(row)
    return rows


def summarize(root: Path) -> dict:
    anneal = _rows(root, "anneal")
    crest = _rows(root, "crest")
    start = {row["start_sha256"] for row in anneal + crest}
    hardware = {row["hardware_sha256"] for row in anneal + crest}
    gates = {row["isomer_gate_A"] for row in anneal + crest}
    if len(start) != 1 or len(hardware) != 1 or len(gates) != 1:
        raise SystemExit(
            f"shared inputs diverged start={start} hardware={hardware} gates={gates}"
        )
    anneal_hits = sum(1 for row in anneal if row["hit"] is True)
    crest_hits = sum(1 for row in crest if row["hit"] is True)
    anneal_walls = [Decimal(row["wall_seconds"]) for row in anneal]
    crest_walls = [Decimal(row["wall_seconds"]) for row in crest]
    differences = [left - right for left, right in zip(anneal_walls, crest_walls)]
    floats = [float(value) for value in differences]
    low, high, nonnegative = _bootstrap([[value] for value in floats], 20261026)
    anneal_wilson = wilson(anneal_hits, 32, WILSON_Z)
    crest_wilson = wilson(crest_hits, 32, WILSON_Z)
    return {
        "anneal_hits": anneal_hits,
        "anneal_median_wall_s": format(even_median_decimal(anneal_walls), "f"),
        "anneal_wilson_95": [anneal_wilson[0], anneal_wilson[1]],
        "crest_hits": crest_hits,
        "crest_median_wall_s": format(even_median_decimal(crest_walls), "f"),
        "crest_wilson_95": [crest_wilson[0], crest_wilson[1]],
        "environment": "new",
        "hardware_sha256": hardware.pop(),
        "isomer_gate_A": gates.pop(),
        "n": 32,
        "paired_median_s": format(even_median_decimal(differences), "f"),
        "paired_wall_ci95": [low, high],
        "paired_wall_ci95_6": [float(f"{low:.6f}"), float(f"{high:.6f}")],
        "paired_nonnegative_replicates": nonnegative,
        "replicates": 100000,
        "start_sha256": start.pop(),
        "status": "produced-by-rule",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--hardware", type=Path, required=True)
    args = parser.parse_args()
    payload, digest = shared_hardware_payload()
    report = summarize(args.root)
    if report["hardware_sha256"] != digest:
        raise SystemExit("status hardware digest disagrees with this machine")
    args.hardware.parent.mkdir(parents=True, exist_ok=True)
    args.hardware.write_text(payload, encoding="utf-8")
    args.summary.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(args.summary.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
