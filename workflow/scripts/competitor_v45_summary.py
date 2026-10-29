#!/usr/bin/env python3
"""PAR-2, hits, and wall medians for the v4.5 competitor cells."""

from __future__ import annotations

import argparse
import json
from decimal import Decimal
from pathlib import Path

from workflow.scripts.water_v7_summary import even_median_decimal

ROOT = Path(__file__).resolve().parents[2]
LJ_ARMS = (
    ("gmin", "lj38", 2000, 72, 400_000),
    ("ase_mh", "lj38", 2000, 72, 400_000),
    ("agox", "lj38", 2000, 72, 400_000),
    ("gmin", "lj98", 2000, 48, 4_000_000),
    ("ase_mh", "lj98", 2000, 48, 4_000_000),
    ("agox", "lj98", 2000, 48, 4_000_000),
)
WATER_ARMS = (
    ("ase_mh", "h2o6_pbe", 0, 32, 4_000),
    ("agox", "h2o6_pbe", 0, 32, 4_000),
    ("ase_mh", "h2o6_petmad", 0, 32, 4_000),
    ("agox", "h2o6_petmad", 0, 32, 4_000),
)
# Default summary is the Lennard-Jones head-to-head. Water is selected by system.
ARMS = LJ_ARMS


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _arm(method: str, system: str, first: int, count: int, budget: int) -> dict:
    rows = []
    for seed in range(first, first + count):
        path = ROOT / "results" / "competitors" / method / system / f"seed-{seed}" / "status.json"
        row = _load(path)
        if int(row["seed"]) != seed or row.get("method") != method or not row.get("measurement"):
            raise SystemExit(f"{path} is not a measured {method} row")
        if int(row["budget"]) != budget:
            raise SystemExit(f"{path} budget is {row['budget']}")
        rows.append(row)
    charged = []
    for row in rows:
        if row["hit"]:
            if row["calls_to_hit"] is None:
                raise SystemExit(f"seed {row['seed']} hit without calls_to_hit")
            charged.append(int(row["calls_to_hit"]))
        else:
            charged.append(2 * budget)
    walls = [Decimal(str(row["wall_seconds"])) for row in rows]
    hits = sum(1 for row in rows if row["hit"])
    return {
        "budget": budget,
        "call_par2": format(Decimal(sum(charged)) / Decimal(len(rows)), "f"),
        "hits": hits,
        "method": method,
        "n": len(rows),
        "seed_first": first,
        "system": system,
        "wall_median_s": format(even_median_decimal(walls), "f"),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--method", action="append", default=[])
    parser.add_argument("--system", action="append", default=[])
    args = parser.parse_args()
    chosen = set(args.method)
    systems = set(args.system)
    catalog = LJ_ARMS + WATER_ARMS
    arms = []
    for item in catalog:
        if chosen and item[0] not in chosen:
            continue
        if systems:
            if item[1] in systems:
                arms.append(item)
        elif item[1] in {"lj38", "lj98"}:
            arms.append(item)
    if not arms:
        raise SystemExit("no competitor arms matched the requested method and system")
    report = {
        "arms": [_arm(*item) for item in arms],
        "par2": "calls to first hit, or twice the cap on a miss",
        "rule": "competitor_cell",
        "tolerance": "0.001",
    }
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.summary.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
