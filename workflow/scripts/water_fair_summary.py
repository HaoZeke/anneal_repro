"""Hits, walls, and the paired wall interval for the v7 water scope.

Three windows, ensembles 0-31. The default anneal arm leaves
WATER_POLISH_EXTERNAL unset. The polish arm sets it to 1. CREST is the
same command on every window. The paired interval is the v7 primary
bootstrap: Python random.Random, one draw per pair, 100000 replicates,
Hyndman-Fan type 7, seed 20261026. A pair is anneal wall_seconds minus
the CREST process wall in the same window and ensemble.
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

WINDOWS = ("window1", "window2", "window3")
ANNEAL_ARMS = ("anneal", "polish")
GATE = "0.784112"
START = "faaba2431950230f1c57c5bfed88889e2636ed05d5f8cd1ad142ccec8838c99a"
PAIRS = 96


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _rows(root: Path, window: str, arm: str) -> list[dict]:
    rows = []
    for seed in range(32):
        path = root / window / arm / f"ensemble-{seed:04d}" / "status.json"
        row = _load(path)
        if int(row["seed"]) != seed:
            raise SystemExit(f"{path} seed is {row['seed']}")
        if row.get("window") != window or row.get("arm") != arm:
            raise SystemExit(f"{path} window/arm is {row.get('window')}/{row.get('arm')}")
        rows.append(row)
    return rows


def _arm_report(anneal: list[dict], crest: list[dict]) -> dict:
    anneal_hits = sum(1 for row in anneal if row["hit"] is True)
    crest_hits = sum(1 for row in crest if row["hit"] is True)
    anneal_walls = [Decimal(row["wall_seconds"]) for row in anneal]
    crest_walls = [Decimal(row["wall_seconds"]) for row in crest]
    differences = [left - right for left, right in zip(anneal_walls, crest_walls)]
    floats = [float(value) for value in differences]
    low, high, nonnegative = _bootstrap([[value] for value in floats], 20261026)
    anneal_wilson = wilson(anneal_hits, PAIRS, WILSON_Z)
    crest_wilson = wilson(crest_hits, PAIRS, WILSON_Z)
    return {
        "anneal_hits": anneal_hits,
        "anneal_median_wall_s": format(even_median_decimal(anneal_walls), "f"),
        "anneal_wilson_95": [anneal_wilson[0], anneal_wilson[1]],
        "crest_hits": crest_hits,
        "crest_median_wall_s": format(even_median_decimal(crest_walls), "f"),
        "crest_wilson_95": [crest_wilson[0], crest_wilson[1]],
        "paired_median_s": format(even_median_decimal(differences), "f"),
        "paired_wall_ci95": [low, high],
        "paired_wall_ci95_6": [float(f"{low:.6f}"), float(f"{high:.6f}")],
        "paired_nonnegative_replicates": nonnegative,
    }


def summarize(root: Path) -> dict:
    crest_rows = []
    anneal_rows = {arm: [] for arm in ANNEAL_ARMS}
    per_window = []
    starts = set()
    hardware = set()
    gates = set()
    binaries = set()
    for window in WINDOWS:
        crest = _rows(root, window, "crest")
        crest_rows.extend(crest)
        window_row = {"window": window, "crest_hits": sum(1 for row in crest if row["hit"] is True)}
        for arm in ANNEAL_ARMS:
            rows = _rows(root, window, arm)
            anneal_rows[arm].extend(rows)
            window_row[f"{arm}_hits"] = sum(1 for row in rows if row["hit"] is True)
            window_row[f"{arm}_median_wall_s"] = format(
                even_median_decimal([Decimal(row["wall_seconds"]) for row in rows]), "f"
            )
            for row in rows:
                if arm == "polish" and row.get("external_polish") in {"", "none"}:
                    raise SystemExit(f"{window} polish seed {row['seed']} did not polish")
                if arm == "anneal" and row.get("external_polish") not in {"", "none"}:
                    raise SystemExit(f"{window} default seed {row['seed']} polished")
        window_row["crest_median_wall_s"] = format(
            even_median_decimal([Decimal(row["wall_seconds"]) for row in crest]), "f"
        )
        per_window.append(window_row)
        for row in crest + anneal_rows["anneal"][-32:] + anneal_rows["polish"][-32:]:
            starts.add(row["start_sha256"])
            hardware.add(row["hardware_sha256"])
            gates.add(row["isomer_gate_A"])
            binaries.add(row.get("classifier_sha256") or row["binary_sha256"])
    if starts != {START}:
        raise SystemExit(f"start diverged: {starts}")
    if gates != {GATE}:
        raise SystemExit(f"gate diverged: {gates}")
    if len(hardware) != 1:
        raise SystemExit(f"hardware diverged: {hardware}")
    if len(binaries) != 1:
        raise SystemExit(f"classifier/anneal binaries diverged: {binaries}")
    compared = {}
    for arm in ANNEAL_ARMS:
        if len(anneal_rows[arm]) != PAIRS or len(crest_rows) != PAIRS:
            raise SystemExit("expected 96 pairs")
        compared[arm] = _arm_report(anneal_rows[arm], crest_rows)
    return {
        "anneal_commit": "36086e988c5a71c156ffcbde152bf321a6f5ef25",
        "arms": compared,
        "binary_sha256": binaries.pop(),
        "crest_command": "crest water.xyz -T 1",
        "environment": "new",
        "hardware_sha256": hardware.pop(),
        "isomer_gate_A": GATE,
        "isomer_gate_reason": (
            "half the minimum inter-reference IRA RMSD of the GFN2 "
            "relaxations on this tblite"
        ),
        "n_pairs": PAIRS,
        "polish_commit": "876a2d92d0594225054eb37679918a42dd23badb",
        "replicates": 100000,
        "scored_start_sha256": "e03358ddb1c1f063a7f659ca78cbe62150775442aae2c5de2e757fdb41dcd647",
        "scored_start": "absent; v7 e03358dd cannot be recovered",
        "start_sha256": START,
        "status": "produced-by-rule",
        "windows": list(WINDOWS),
        "per_window": per_window,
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
